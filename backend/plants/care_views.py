from datetime import timedelta
from django.db.models import Q
from .calendar import day_bounds
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, serializers
from rest_framework.response import Response
from rest_framework.views import APIView
from community.models import Notification
from .care_service import record_care, undo_care, hide_undone_care
from .models import CareLog
from .permissions import accessible_plants, scoped_plants
from .plant_views import request_scope
from .serializers import CareLogSerializer, PlantReadSerializer

class CareRecordView(APIView):
    def post(self, request, pk):
        plant, log = record_care(request.user, pk, request.data)
        return Response({
            "plant": PlantReadSerializer(plant, context={"request": request}).data,
            "log": CareLogSerializer(log, context={"request": request}).data,
        }, status=201)

class CareUndoView(APIView):
    def post(self, request, pk, log_id):
        plant, log = undo_care(request.user, pk, log_id)
        return Response({"plant": PlantReadSerializer(plant, context={"request": request}).data,
                         "log": CareLogSerializer(log, context={"request": request}).data})

class CareLogDeleteView(APIView):
    def delete(self, request, pk, log_id):
        hide_undone_care(request.user, pk, log_id)
        return Response(status=204)

class CareHistoryView(generics.ListAPIView):
    serializer_class = CareLogSerializer

    def get_queryset(self):
        plants = scoped_plants(self.request.user, request_scope(self.request))
        plant_id = self.request.query_params.get("plant")
        if plant_id:
            plant_id = serializers.UUIDField().run_validation(plant_id)
            get_object_or_404(accessible_plants(self.request.user), pk=plant_id)
            plants = plants.filter(pk=plant_id)
        queryset = CareLog.objects.filter(plant__in=plants, hidden_at__isnull=True).select_related("plant", "actor", "undone_by")
        self.total_visible = queryset.count()
        search = self.request.query_params.get('search', '').strip()
        if search:
            queryset = queryset.filter(Q(plant__nickname__icontains=search) | Q(plant__custom_species__icontains=search) | Q(plant__species__name__zh__icontains=search) | Q(plant__species__name__en__icontains=search) | Q(plant__species__scientific__icontains=search))
        date = self.request.query_params.get('date')
        if date:
            date = serializers.DateField().run_validation(date)
            start, end = day_bounds(self.request, date)
            queryset = queryset.filter(timestamp__gte=start, timestamp__lt=end)
        return queryset

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        response.data['total_visible'] = self.total_visible
        return response

class DashboardView(APIView):
    def get(self, request):
        plants = scoped_plants(request.user, request_scope(request))
        from community.reminders import refresh_daily
        refresh_daily(request)
        start, end = day_bounds(request)
        return Response({
            "plants": plants.count(),
            "due": plants.filter(next_check_at__gte=start, next_check_at__lt=end).count(),
            "overdue": plants.filter(next_check_at__lt=start).count(),
            "scheduled": plants.filter(next_check_at__gte=end).count(),
            "history": CareLog.objects.filter(plant__in=plants, undone_at__isnull=True).count(),
            "unread": Notification.objects.filter(recipient=request.user, is_read=False).count(),
            "server_time": timezone.now(),
        })
