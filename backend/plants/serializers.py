from datetime import timedelta
from io import BytesIO
from pathlib import Path
from django.core.files.base import ContentFile
from django.utils import timezone
from PIL import Image, ImageOps
from rest_framework import serializers
from accounts.serializers import PublicUserSerializer
from .models import CareLog, PlantAccess, PlantSpecies, UserPlant

class PlantSpeciesSerializer(serializers.ModelSerializer):
    type = serializers.CharField(source="art_type", read_only=True)
    check = serializers.JSONField(source="check_guidance", read_only=True)

    class Meta:
        model = PlantSpecies
        fields = ["id", "slug", "name", "scientific", "type", "color", "difficulty", "light", "water", "check", "tip", "beginner", "drought_tolerant"]

class PlantReadSerializer(serializers.ModelSerializer):
    species = PlantSpeciesSerializer()
    owner = PublicUserSerializer()
    can_edit = serializers.SerializerMethodField()
    can_remind_friend = serializers.SerializerMethodField()
    caretakers = serializers.SerializerMethodField()
    check_status = serializers.SerializerMethodField()
    cover_url = serializers.SerializerMethodField()

    class Meta:
        model = UserPlant
        fields = ["id", "species", "owner", "nickname", "location", "owner_notes", "cover_url", "next_check_at", "created_at", "can_edit", "can_remind_friend", "caretakers", "check_status", "custom_species", "check_interval_hours", "schedule_override"]

    def get_can_remind_friend(self, plant):
        annotated = getattr(plant, '_can_remind_friend', None)
        if annotated is not None:
            return bool(annotated)
        from community.reminders import eligible
        return bool(eligible(plant, self.context['request'].user))

    def get_caretakers(self, plant):
        # Only the owner receives their full active shared-care list; no email
        # or unrelated grants are exposed to caretakers or other accounts.
        if plant.owner_id != self.context['request'].user.id:
            return []
        accesses = getattr(plant, '_shared_accesses', None)
        if accesses is None:
            accesses = plant.accesses.filter(active=True).select_related('caretaker').order_by('id')
        return PublicUserSerializer([access.caretaker for access in accesses], many=True).data

    def get_cover_url(self, plant):
        if not plant.cover:
            return None
        return f"/api/plants/{plant.pk}/cover/?v={Path(plant.cover.name).stem}"

    def get_can_edit(self, plant):
        return plant.owner_id == self.context["request"].user.id

    def get_check_status(self, plant):
        from .calendar import check_status
        return check_status(plant, self.context.get("request"))

class PlantWriteSerializer(serializers.ModelSerializer):
    cover = serializers.ImageField(required=False, allow_null=True)
    confirm_species_change = serializers.BooleanField(write_only=True, required=False)
    check_interval_hours = serializers.IntegerField(min_value=1, max_value=8760, allow_null=True, required=False)

    class Meta:
        model = UserPlant
        fields = ["species", "nickname", "location", "owner_notes", "next_check_at", "cover", "custom_species", "check_interval_hours", "schedule_override", "confirm_species_change"]

    def validate_cover(self, value):
        if value is None:
            return value
        if value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("图片不能超过 5 MB。 / Image must be under 5 MB.")
        try:
            with Image.open(value) as image:
                if image.format not in {"JPEG", "PNG", "WEBP"}:
                    raise serializers.ValidationError("请选择 JPG、PNG 或 WebP 图片。 / Choose JPG, PNG or WebP.")
                if image.width * image.height > 25_000_000:
                    raise serializers.ValidationError("图片不能超过 2500 万像素。 / Image must be at most 25 megapixels.")
                # 统一方向并重新编码，去除 EXIF 等元数据，限制存储及展示尺寸。
                image = ImageOps.exif_transpose(image)
                image.thumbnail((2000, 2000))
                rgba = image.convert("RGBA")
                flattened = Image.new("RGB", rgba.size, "white")
                flattened.paste(rgba, mask=rgba.getchannel("A"))
                output = BytesIO()
                flattened.save(output, format="JPEG", quality=88)
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            raise serializers.ValidationError("图片损坏或无法读取。 / Image is corrupt or unreadable.") from error
        return ContentFile(output.getvalue(), name="cover.jpg")

    def validate(self, attrs):
        confirmed = attrs.pop("confirm_species_change", False)
        changed = self.instance and (
            ("species" in attrs and getattr(attrs["species"], "pk", None) != self.instance.species_id) or
            ("custom_species" in attrs and attrs["custom_species"] != self.instance.custom_species)
        )
        if changed and not confirmed:
            raise serializers.ValidationError("请确认品种更正。 / Confirm the species correction.")
        if "next_check_at" in attrs:
            attrs["schedule_override"] = True
        return attrs

class CareLogSerializer(serializers.ModelSerializer):
    actor = PublicUserSerializer()
    can_undo = serializers.SerializerMethodField()
    undone_by_user = PublicUserSerializer(source="undone_by", read_only=True)
    can_delete = serializers.SerializerMethodField()

    def get_can_delete(self, log):
        request = self.context.get("request")
        return bool(request and request.user.id == log.plant.owner_id and log.undone_at and not log.hidden_at)

    def get_can_undo(self, log):
        user = self.context.get("request")
        if not user:
            return False
        user = user.user
        return (not log.hidden_at and not log.undone_at and log.previous_check_at is not None and
                log.timestamp >= timezone.now() - timedelta(minutes=15) and
                (log.actor_id == user.id or log.plant.owner_id == user.id) and
                not log.plant.care_logs.filter(undone_at__isnull=True, id__gt=log.id).exists())

    plant_name = serializers.CharField(source="plant.nickname")
    plant_location = serializers.CharField(source="plant.location")

    class Meta:
        model = CareLog
        fields = ["id", "plant", "plant_name", "plant_location", "actor", "role", "observation", "outcome", "timestamp", "undone_at", "undone_by", "undone_by_user", "can_undo", "can_delete", "hidden_at", "notes"]
        read_only_fields = fields

class CareInputSerializer(serializers.Serializer):
    notes = serializers.CharField(required=False, allow_blank=True, max_length=500, default="", trim_whitespace=False)
    request_id = serializers.UUIDField(required=False)
    observation = serializers.ChoiceField(choices=CareLog.OBSERVATIONS)
    outcome = serializers.ChoiceField(choices=CareLog.OUTCOMES)
    confirmed = serializers.BooleanField()

    def validate(self, attrs):
        if not attrs["confirmed"]:
            raise serializers.ValidationError("Confirm that you have checked the plant first.")
        if attrs["outcome"] == "watered" and attrs["observation"] != "dry":
            raise serializers.ValidationError("Damp or uncertain soil cannot be recorded as watered.")
        return attrs

class PlantAccessSerializer(serializers.ModelSerializer):
    caretaker = PublicUserSerializer()

    class Meta:
        model = PlantAccess
        fields = ["id", "caretaker", "active", "created_at"]
