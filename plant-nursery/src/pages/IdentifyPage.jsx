import { useEffect, useRef, useState } from 'react'
import PageHeading from '../components/PageHeading'
import Icon from '../components/Icon'
import useApiResource from '../hooks/useApiResource'
import {
  api,
  errorMessage,
  getRecognitionCapability,
  recognizeImage,
} from '../services/api'

const imageTypes = ['image/jpeg', 'image/png', 'image/webp']
const maxImageBytes = 5 * 1024 * 1024
const uploadErrorCodes = [
  'invalid_image',
  'image_too_small',
  'pixel_limit',
  'unsupported_format',
  'animated_image',
  'file_too_large',
  'request_too_large',
  'service_busy',
  'recognition_unavailable',
]

function matchesSpecies(species, suggestion) {
  return (
    species?.id === suggestion.species_id &&
    species.scientific === suggestion.scientific_name
  )
}

function readPredictions(response) {
  const predictions = response?.predictions
  if (
    !Array.isArray(predictions) ||
    predictions.length !== 3 ||
    !predictions.every(
      (entry, index) =>
        entry?.rank === index + 1 &&
        Number.isInteger(entry.class_index) &&
        entry.class_index >= 0 &&
        entry.class_index < 10 &&
        typeof entry.common_name === 'string' &&
        typeof entry.scientific_name === 'string' &&
        (entry.species_id === null ||
          (Number.isInteger(entry.species_id) && entry.species_id > 0)),
    ) ||
    new Set(predictions.map((entry) => entry.class_index)).size !== 3
  ) {
    throw new Error('Invalid recognition response')
  }
  return predictions
}

function recognitionMessage(error, t, language) {
  if (error.code === 'network_error') {
    return t(
      '上传超时或连接中断。请重试；若问题持续，请选择较小的图片。',
      'The upload timed out or the connection closed. Retry, or choose a smaller image if it keeps failing.',
    )
  }
  if (error.status === 403) {
    return t(
      '安全验证失败。请刷新页面后重新选择图片并重试。',
      'The security check failed. Refresh the page, select the image, and try again.',
    )
  }
  if (uploadErrorCodes.includes(error.code) && error.messages?.[language]) {
    return errorMessage(error, language)
  }
  if (error.code === 'recognition_disabled') {
    return t('当前未启用植物识别。', 'Plant recognition is turned off.')
  }
  return t(
    '暂时无法识别这张图片。请重试或手动查找品种。',
    'Recognition is temporarily unavailable. Retry or search the plant guides.',
  )
}

export default function IdentifyPage({ t, language, onNavigate, onSpecies }) {
  const fileInput = useRef(null)
  const objectUrl = useRef(null)
  const activeRequest = useRef(null)
  const resultHeading = useRef(null)
  const [capability, setCapability] = useState('loading')
  const [capabilityCheck, setCapabilityCheck] = useState(0)
  const [image, setImage] = useState(null)
  const [fileError, setFileError] = useState(null)
  const [requestError, setRequestError] = useState(null)
  const [recognizing, setRecognizing] = useState(false)
  const [predictions, setPredictions] = useState(null)
  const [selection, setSelection] = useState(null)
  const [confirmed, setConfirmed] = useState(null)
  const [guideStatus, setGuideStatus] = useState(null)

  const catalog = useApiResource(
    capability === 'enabled' ? '/species/' : null,
    { all: true },
  )

  useEffect(() => {
    const controller = new AbortController()
    getRecognitionCapability(controller.signal)
      .then((data) => {
        if (controller.signal.aborted) return
        if (typeof data?.enabled !== 'boolean') {
          setCapability('unavailable')
        } else {
          setCapability(data.enabled ? 'enabled' : 'disabled')
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) setCapability('unavailable')
      })
    return () => controller.abort()
  }, [capabilityCheck])

  useEffect(
    () => () => {
      activeRequest.current?.abort()
      activeRequest.current = null
      if (objectUrl.current) URL.revokeObjectURL(objectUrl.current)
      objectUrl.current = null
    },
    [],
  )

  useEffect(() => {
    if (predictions) resultHeading.current?.focus()
  }, [predictions, confirmed])

  function clearResult() {
    activeRequest.current?.abort()
    activeRequest.current = null
    setRecognizing(false)
    setRequestError(null)
    setPredictions(null)
    setSelection(null)
    setConfirmed(null)
    setGuideStatus(null)
  }

  function clearImage() {
    clearResult()
    if (objectUrl.current) URL.revokeObjectURL(objectUrl.current)
    objectUrl.current = null
    setImage(null)
    setFileError(null)
  }

  function chooseImage(event) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return

    clearImage()
    if (!imageTypes.includes(file.type)) {
      setFileError('format')
    } else if (file.size > maxImageBytes) {
      setFileError('size')
    } else if (!file.size) {
      setFileError('invalid')
    } else {
      const url = URL.createObjectURL(file)
      objectUrl.current = url
      setImage({ file, url, ready: false })
    }
  }

  function retake() {
    clearImage()
    fileInput.current.value = ''
    fileInput.current.focus()
    fileInput.current.click()
  }

  async function recognize() {
    if (capability !== 'enabled' || !image?.ready || activeRequest.current)
      return
    clearResult()
    const controller = new AbortController()
    activeRequest.current = controller
    setRecognizing(true)
    try {
      const data = await recognizeImage(image.file, controller.signal)
      if (controller.signal.aborted) return
      setPredictions(readPredictions(data))
    } catch (error) {
      if (controller.signal.aborted) return
      if (error.code === 'recognition_disabled') setCapability('disabled')
      setRequestError(error)
    } finally {
      if (activeRequest.current === controller) {
        activeRequest.current = null
        setRecognizing(false)
      }
    }
  }

  async function openGuide(candidate) {
    if (!candidate.species_id || activeRequest.current) return
    const controller = new AbortController()
    activeRequest.current = controller
    setGuideStatus('loading')
    try {
      const species = await api('/species/' + candidate.species_id + '/', {
        signal: controller.signal,
      })
      if (controller.signal.aborted) return
      if (!matchesSpecies(species, candidate)) {
        setGuideStatus('unavailable')
        return
      }
      setGuideStatus('available')
      onSpecies(species)
    } catch {
      if (!controller.signal.aborted) setGuideStatus('unavailable')
    } finally {
      if (activeRequest.current === controller) activeRequest.current = null
    }
  }

  function confirm(event) {
    event.preventDefault()
    if (selection === null || confirmed !== null || activeRequest.current)
      return
    if (selection === 'none') {
      setConfirmed('none')
      return
    }
    const candidate = predictions.find((entry) => entry.class_index === selection)
    if (candidate) {
      setConfirmed(candidate)
      if (candidate.species_id) openGuide(candidate)
    }
  }

  function candidateName(candidate) {
    if (language === 'zh') {
      const species = catalog.data?.find((item) => matchesSpecies(item, candidate))
      if (species?.name?.zh) return species.name.zh
    }
    return candidate.common_name
  }

  const guideUnavailable =
    confirmed !== null &&
    confirmed !== 'none' &&
    (confirmed.species_id === null || guideStatus === 'unavailable')
  const fileMessages = {
    format: t('请选择 JPG、PNG 或 WebP 图片。', 'Choose a JPEG, PNG or WebP image.'),
    size: t('图片不能超过 5 MiB。', 'Choose an image no larger than 5 MiB.'),
    invalid: t('无法读取这张图片，请重新选择。', 'This image could not be read. Choose another file.'),
  }

  return (
    <>
      <PageHeading
        eyebrow="MEET YOUR NEXT PLANT"
        title={t('查找 / 识别植物', 'Find / identify a plant')}
        description={t(
          '选择一张照片，查看品种建议，或手动查找养护指南。',
          'Choose a photo for species suggestions, or browse plant guides.',
        )}
      />
      <p className="notice">
        <Icon name="scan" />
        {t(
          '识别仅覆盖 10 个目标品种。建议需要你确认，不能作为确定的鉴定结果。',
          'Suggestions are possible matches from ten target species. Confirm your own choice.',
        )}
      </p>
      <div className="identify-grid">
        <section className="panel">
          <h2>{t('本地图片预览', 'Local image preview')}</h2>
          <p className="muted identify-photo-tip">
            {t(
              '对焦植物，拍清叶片和可辨认的特征，避免严重模糊或遮挡。',
              'Keep the plant in focus. Show the leaves and other identifying features, and avoid heavy blur or obstructions.',
            )}
          </p>
          <label className="upload-area">
            {image ? (
              <img
                key={image.url}
                src={image.url}
                alt={t('所选植物图片预览', 'Preview of the selected plant image')}
                onLoad={() => {
                  setImage((current) =>
                    current?.url === image.url
                      ? { ...current, ready: true }
                      : current,
                  )
                }}
                onError={() => {
                  if (objectUrl.current !== image.url) return
                  clearImage()
                  setFileError('invalid')
                }}
              />
            ) : (
              <>
                <Icon name="upload" size={38} />
                <strong>{t('点击选择图片', 'Choose an image')}</strong>
                <span>JPG / PNG / WebP · 5 MiB</span>
              </>
            )}
            <input
              ref={fileInput}
              type="file"
              accept={imageTypes.join(',')}
              onChange={chooseImage}
              aria-label={t('选择本地图片', 'Choose a local image')}
            />
          </label>
          {image && <p className="small-print identify-filename">{image.file.name}</p>}
          {fileError && <p className="form-error" role="alert">{fileMessages[fileError]}</p>}
          {requestError && (
            <p className="form-error" role="alert">
              {recognitionMessage(requestError, t, language)}
            </p>
          )}
          <button
            type="button"
            className="button secondary full-width"
            onClick={recognize}
            disabled={
              capability !== 'enabled' ||
              !image?.ready ||
              recognizing ||
              guideStatus === 'loading'
            }
          >
            {recognizing
              ? t('正在识别…', 'Recognizing…')
              : requestError
                ? t('重试识别', 'Retry recognition')
                : t('识别植物', 'Recognize plant')}
          </button>
          {recognizing && (
            <p className="muted identify-status" role="status">
              {t('正在提交图片并查找品种建议。', 'Submitting the image and finding suggestions.')}
            </p>
          )}
          {capability === 'loading' && (
            <p className="muted identify-status" role="status">
              {t('正在检查识别服务…', 'Checking recognition availability…')}
            </p>
          )}
          {capability === 'disabled' && !requestError && (
            <p className="muted identify-status" role="status">
              {t('当前未启用植物识别。', 'Plant recognition is turned off.')}
            </p>
          )}
          {capability === 'unavailable' && (
            <div className="identify-status">
              <p className="muted" role="alert">
                {t('识别服务暂时不可用。你仍可预览图片并手动查找。', 'Recognition is unavailable. You can still preview the image and browse plant guides.')}
              </p>
              <button
                type="button"
                className="text-button"
                onClick={() => {
                  setCapability('loading')
                  setCapabilityCheck((check) => check + 1)
                }}
              >
                {t('重新检查识别服务', 'Check recognition again')}
              </button>
            </div>
          )}
        </section>
        <section className="panel result-panel">
          {confirmed === 'none' ? (
            <>
              <h2 ref={resultHeading} tabIndex={-1}>{t('品种未确定', 'Left unidentified')}</h2>
              <p className="muted">
                {t('你可以查找养护指南，或重新拍一张更清晰的照片。', 'Search the plant guides or retake the photo for a clearer view.')}
              </p>
            </>
          ) : confirmed ? (
            <>
              <h2 ref={resultHeading} tabIndex={-1}>{t('你确认的品种', 'Your confirmed choice')}</h2>
              <p><strong>{candidateName(confirmed)}</strong></p>
              <p className="scientific" lang="la">{confirmed.scientific_name}</p>
              {guideStatus === 'loading' && (
                <p className="muted" role="status">{t('正在查找养护指南…', 'Looking up the care guide…')}</p>
              )}
              {guideUnavailable && (
                <p className="muted" role="status">
                  {t('这个品种目前没有可用的 PlantPal 养护指南。', 'A PlantPal care guide is currently unavailable for this species.')}
                </p>
              )}
              {confirmed.species_id !== null && guideStatus !== 'loading' && (
                <button type="button" className="button secondary" onClick={() => openGuide(confirmed)}>
                  {guideUnavailable ? t('重试查找指南', 'Retry guide lookup') : t('查看养护指南', 'View care guide')}
                </button>
              )}
            </>
          ) : predictions ? (
            <>
              <h2 ref={resultHeading} tabIndex={-1}>{t('品种建议', 'Species suggestions')}</h2>
              <form onSubmit={confirm}>
                <fieldset className="identify-candidates">
                  <legend>{t('请选择一个品种，或选择“都不是”。', 'Choose a species or select None of these.')}</legend>
                  {predictions.map((candidate) => (
                    <label className="identify-candidate" key={candidate.class_index}>
                      <input
                        type="radio"
                        name="identify-choice"
                        checked={selection === candidate.class_index}
                        onChange={() => setSelection(candidate.class_index)}
                      />
                      <span>
                        <strong>{candidateName(candidate)}</strong>
                        <span className="scientific" lang="la">{candidate.scientific_name}</span>
                      </span>
                    </label>
                  ))}
                  <label className="identify-candidate">
                    <input
                      type="radio"
                      name="identify-choice"
                      checked={selection === 'none'}
                      onChange={() => setSelection('none')}
                    />
                    <span>{t('都不是', 'None of these')}</span>
                  </label>
                </fieldset>
                <button type="submit" className="button primary" disabled={selection === null}>
                  {t('确认选择', 'Confirm choice')}
                </button>
              </form>
            </>
          ) : (
            <div className="result-placeholder">
              <Icon name="book" size={40} />
              <h3>{t('已经知道品种？', 'Know the species already?')}</h3>
              <p>
                {t('搜索品种，阅读指南，并手动添加一盆自己的植物。', 'Search the species, read its guide and manually add your plant.')}
              </p>
            </div>
          )}
          <div className={predictions ? 'identify-actions' : 'identify-actions identify-actions-centered'}>
            <button type="button" className="button secondary" onClick={() => onNavigate('guides')}>
              {t('搜索养护指南', 'Search plant guides')}
            </button>
            {image && (
              <button type="button" className="button secondary" onClick={retake}>
                {t('重拍照片', 'Retake photo')}
              </button>
            )}
          </div>
        </section>
      </div>
    </>
  )
}
