# Identify a plant in PlantPal

## Start the local demo

Use the provisioned macOS arm64 recognition environment and checkpoint. If this is a fresh checkout, prepare them first. [Recognition runtime setup](phase9b_runtime_setup.md)

Run these commands in separate terminals from the repository root.

```sh
# Terminal A
PLANTPAL_RECOGNITION_ENABLED=true PLANTPAL_RECOGNITION_DEVICE=cpu pnpm dev:recognition
```

```sh
# Terminal B
pnpm dev
```

Open [PlantPal](http://127.0.0.1:5173/). Django runs on port 8000 and Vite sends the browser's API requests there. Stop each process with **Ctrl+C**. To use manual guide mode, restart the backend with `PLANTPAL_RECOGNITION_ENABLED=false pnpm dev:backend`.

## Find and confirm a species

1. Open **Find / identify**. Choose a JPEG, PNG or WebP of up to 5 MiB. Keep the plant in focus and show visible leaves and distinguishing features. Avoid heavy blur and obstructions.
2. Check the preview, then select **Recognize plant**. PlantPal sends the photo to local Django at this step. It shows three suggested matches from its ten supported species.
3. Select one suggestion, then choose **Confirm choice**. The selection represents your judgment. If none fits, select **None of these** and confirm to leave the plant unidentified. **Retake photo** clears the previous photo and choice and opens the picker.
4. When a verified guide exists, PlantPal opens its existing care details. Guests can read the guide. To add a pot, sign in and explicitly submit the **Add to my plants** form with a nickname and location. The recognition photo stays separate from the optional cover field.
5. When the confirmed species has no available guide, PlantPal keeps the chosen name visible. Use **Search plant guides** or try another photo. If a mapped guide temporarily fails to load, **Retry guide lookup** checks it again.

If recognition is unavailable, preview and **Search plant guides** remain available. Use **Check recognition again** after restarting the backend. If an upload times out or the connection closes, retry or use a smaller image. For a security-check error, refresh the browser before uploading again.

## 中文操作

1. 进入 **查找 / 识别**，选择不超过 5 MiB 的 JPG、PNG 或 WebP 图片。让植物对焦，拍清叶片及可辨认的特征。
2. 检查预览，点击 **识别植物**。本地服务会在十个支持的品种中给出三个建议。
3. 选择一个品种并点击 **确认选择**。也可以选择 **都不是**，保留未确定状态。点击 **重拍照片** 会清空上一张照片和选择。
4. 有已核对的品种记录时，可以打开原有养护指南。游客可浏览，登录后需要填写昵称和位置并点击 **添加到我的植物**。如需设置封面，在表单中另行上传。
5. 如果识别或养护指南暂时不可用，可以重试或点击 **搜索养护指南**，继续手动查找。
