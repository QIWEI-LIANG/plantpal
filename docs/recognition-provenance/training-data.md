# Training-data provenance

PlantPal-Indoor-10 V0.1.0 comprises ten scientific-name classes. The frozen version selected 300 reviewed images from 450 candidates, split into 210 training, 45 validation and 45 test images with seed 405. Phase 5C used the training partition for fine-tuning and selected the checkpoint on validation. Phase 9B used three previously designated validation records and generated engineering images for parity. [Frozen dataset and selection provenance](../../backend/recognition/artifacts/metadata.json)

The Lab obtained originals through the iNaturalist observation API and iNaturalist Open Data image host. Admission required image-level CC0 1.0 or CC BY 4.0 rights evidence, recorded credit, original bytes matching the acquisition record and an approved human review. The source image licenses attach to their respective originals. The initializer's separate Apache-2.0 grant is archived alongside this record.

The Lab retains the full attribution and split ledgers under `data/PlantPal-Indoor-10/curated/V0.1.0/`. They contain asset IDs, contributor credits, source links, image license URLs, split assignment and image-integrity data. Neither the application nor the migrated inference engine needs the ledgers at runtime.

| Lab record | SHA-256 |
| --- | --- |
| `dataset_version.json` | `fadd19331202a75988c9cbcf407d2201bc631382dcc8c45ba9651dfe15a4548a` |
| `attribution.csv` | `25a1a93392ea2c2916caf722f96718570625f3ad0c20bde1ec60e10173a91ce8` |
| `train.jsonl` | `3cb08a369f60603fa3f1fc4fe3954ac0f558eec0642207f1d942091302845246` |
| `validation.jsonl` | `ce4b57ee2052fe22e38704cf4eb10116039ba2dda57e528de5c4d3390ef0d293` |
| `class_to_idx.json` | `c016fbe0def6f364eb1e716a64f00904e84ecccad6eff75d3dc422302af2c3b5` |
