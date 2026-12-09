# PlantPal MobileNetV3-Small modification notice

The initializer is `timm/mobilenetv3_small_100.lamb_in1k`, publisher revision `76b303ec28c466e9df37f4745dfb7aef20ab87ae`. Its archived model card credits MobileNetV3, timm and the LAMB recipe related to ResNet Strikes Back. The publisher reports ImageNet-1K pretraining. The exact pretrained variant is listed under Apache-2.0. The acquisition receipt binds the archived card, config, license text and publisher metadata to the pinned release. [Publisher model card](https://huggingface.co/timm/mobilenetv3_small_100.lamb_in1k/blob/76b303ec28c466e9df37f4745dfb7aef20ab87ae/README.md) · [Publisher weight-license table](https://huggingface.co/docs/timm/v1.0.31/models/mobilenetv3#pretrained-weights) · [Apache License 2.0](Apache-2.0.txt)

PlantPal-Recognition-Lab replaced the 1,000-class head with ten outputs and fine-tuned the model using PlantPal-Indoor-10 V0.1.0. It selected the formal Stage 2, epoch 5 checkpoint on validation and exported model tensors as Safetensors. The derivative uses `plantpal_shared_224_v1` evaluation preprocessing. Phase 9B integrated the exact selected bytes for local, noncommercial coursework use.

- Model version `plantpal-indoor10-v0.1.0-phase5c-stage2-epoch5-7fd1bdc3ee66`.
- SHA-256 `7fd1bdc3ee6609160c148d9a246e408904696302ab012510f1d5e23fd42ae81b`.
- Formal inference file size 6,182,904 bytes. The initializer, training data and fine-tuned weights stay local. Publication or redistribution requires a separate provenance and rights review.

[Training-data provenance](training-data.md) · [Acquisition receipt](acquisition.json)
