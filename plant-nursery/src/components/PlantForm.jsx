import { useEffect, useRef, useState } from 'react'
import useApiResource from '../hooks/useApiResource'
import useMutation from '../hooks/useMutation'
import AsyncState from './AsyncState'
import { toLocalDateTime } from '../data/formatters'

export default function PlantForm({
  initial = {},
  onSubmit,
  onSuccess,
  t,
  language,
  submitLabel,
  formId,
  showSchedule = true,
  allowSpecies = false,
}) {
  const catalog = useApiResource(allowSpecies ? '/species/' : null, { all: true })
  const [speciesId, setSpeciesId] = useState(initial.species?.id ? String(initial.species.id) : '')
  const [customSpecies, setCustomSpecies] = useState(initial.custom_species || '')
  const [confirmedSpecies, setConfirmedSpecies] = useState(false)
  const [interval, setInterval] = useState(initial.check_interval_hours || '')
  const speciesChanged = allowSpecies && initial.id && (speciesId !== String(initial.species?.id || '') || customSpecies !== (initial.custom_species || ''))
  const [nickname, setNickname] = useState(initial.nickname || '')
  const [location, setLocation] = useState(initial.location || '')
  const [notes, setNotes] = useState(initial.owner_notes || '')
  const [cover, setCover] = useState(null)
  const [preview, setPreview] = useState('')
  const [removeCover, setRemoveCover] = useState(false)
  const [fileError, setFileError] = useState('')
  const fileRef = useRef(null)
  const mutation = useMutation()
  useEffect(
    () => () => {
      if (preview) URL.revokeObjectURL(preview)
    },
    [preview],
  )

  function chooseCover(event) {
    const file = event.target.files?.[0]
    if (!file) return
    if (
      !['image/jpeg', 'image/png', 'image/webp'].includes(file.type) ||
      file.size > 5 * 1024 * 1024
    ) {
      setFileError(
        t(
          '请选择 5 MB 以内的 JPG、PNG 或 WebP 图片。',
          'Choose a JPG, PNG or WebP image under 5 MB.',
        ),
      )
      event.target.value = ''
      return
    }
    setFileError('')
    setCover(file)
    setRemoveCover(false)
    setPreview(URL.createObjectURL(file))
  }

  async function submit(event) {
    event.preventDefault()
    if (fileError || (speciesChanged && !confirmedSpecies)) return
    const nextCheck = showSchedule ? new FormData(event.currentTarget).get('next_check_at') : null
    const values = {
      ...(allowSpecies && { species: speciesId ? Number(speciesId) : null, custom_species: speciesId ? '' : customSpecies.trim(), confirm_species_change: confirmedSpecies }),
      check_interval_hours: interval ? Number(interval) : null,
      nickname: nickname.trim(),
      location: location.trim(),
      owner_notes: notes.trim(),
      ...(nextCheck && (!initial.id || nextCheck !== toLocalDateTime(initial.next_check_at)) && { next_check_at: new Date(nextCheck).toISOString() }),
      ...(removeCover && { cover: null }),
    }
    let body = values
    if (cover) {
      body = new FormData()
      Object.entries(values).forEach(([key, value]) => body.append(key, value === null ? '' : value))
      body.append('cover', cover)
    }
    const result = await mutation.run(() => onSubmit(body))
    if (result.ok) {
      setCover(null)
      setPreview('')
      setRemoveCover(false)
      if (fileRef.current) fileRef.current.value = ''
      onSuccess(result.data)
    }
  }
  return (
    <form id={formId} className="stack-form" onSubmit={submit}>
      {allowSpecies && <fieldset className="stack-form">
        <legend>{t('品种与指南', 'Species and guidance')}</legend>
        <label>{t('选择已有指南，或添加自定义植物', 'Choose a guide species, or add a custom plant')}
          <select value={speciesId} onChange={e => { setSpeciesId(e.target.value); setConfirmedSpecies(false) }}>
            <option value="">{t('自定义 / 未知品种', 'Custom / unknown species')}</option>
            {(catalog.data || []).map(s => <option key={s.id} value={s.id}>{s.name[language]}</option>)}
          </select>
        </label>
        <AsyncState error={catalog.error} onRetry={catalog.reload} t={t} language={language} />
        {!speciesId && <><label>{t('品种信息（可选）', 'Species information (optional)')}<input maxLength="150" value={customSpecies} onChange={e => { setCustomSpecies(e.target.value); setConfirmedSpecies(false) }} /></label>
          <p className="small-print">{t('没有此品种的专属指南。请填写主人说明；图片识别仍仅覆盖原有10个品种。', 'No species-specific guide is available. Add owner instructions; image recognition still covers only the existing ten species.')}</p></>}
        {speciesChanged && <label><input type="checkbox" checked={confirmedSpecies} onChange={e => setConfirmedSpecies(e.target.checked)} />{t('确认更正品种。记录、封面和授权保留，检查安排不变。', 'Confirm species correction. History, cover and access remain; the schedule stays unchanged.')}</label>}
      </fieldset>}
      <div className="cover-field">
        <span>{t('植物封面', 'Plant cover')}</span>
        {(preview || (!removeCover && initial.cover_url)) && (
          <div className="cover-preview">
            <img
              src={preview || initial.cover_url}
              alt={t('植物封面预览', 'Plant cover preview')}
            />
          </div>
        )}
        <div className="row-actions">
          <label className="button secondary cover-upload">
            {t('上传 / 更换封面', 'Upload / replace cover')}
            <input
              ref={fileRef}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              onChange={chooseCover}
              aria-label={t('上传植物封面', 'Upload plant cover')}
              disabled={mutation.pending}
            />
          </label>
          {(cover || (!removeCover && initial.cover_url)) && (
            <button
              type="button"
              className="text-button"
              disabled={mutation.pending}
              onClick={() => {
                setCover(null)
                setPreview('')
                setRemoveCover(true)
                setFileError('')
                if (fileRef.current) fileRef.current.value = ''
              }}
            >
              {t('恢复默认插画', 'Use default illustration')}
            </button>
          )}
        </div>
        <small className="muted">
          {t(
            'JPG / PNG / WebP，最大 5 MB；保存后生效。',
            'JPG / PNG / WebP, up to 5 MB. Applied after saving.',
          )}
        </small>
        {fileError && (
          <p className="form-error" role="alert">
            {fileError}
          </p>
        )}
      </div>
      <label>
        {t('这盆植物的昵称', 'Plant nickname')}
        <input
          required
          maxLength="80"
          value={nickname}
          onChange={(event) => setNickname(event.target.value)}
        />
      </label>
      <label>
        {t('位置', 'Location')}
        <input
          required
          maxLength="120"
          value={location}
          onChange={(event) => setLocation(event.target.value)}
          placeholder={t('例如：客厅窗边', 'e.g. Living room window')}
        />
      </label>
      <label>
        {t('主人说明 / 代管说明', 'Owner / caretaker instructions')}
        <textarea
          rows="3"
          maxLength="600"
          value={notes}
          onChange={(event) => setNotes(event.target.value)}
          placeholder={t(
            '提醒代管者观察什么，不确定时该怎么做。',
            'Tell the sitter what to observe and what to do if unsure.',
          )}
        />
      </label>
      <label>{t('重复检查间隔（小时，可选）', 'Recurring check interval (hours, optional)')}
        <input type="number" min="1" max="8760" value={interval} onChange={e => setInterval(e.target.value)} />
        <small className="muted">{t('留空默认24小时；“稍后检查”延后2小时。这是观察提醒，不是自动浇水。', 'Blank uses 24 hours; Check later postpones 2 hours. This reminds you to inspect, not automatically water.')}</small>
      </label>
      {showSchedule && (
        <label>
          {t('下次检查时间', 'Next check time')}
          <input
            type="datetime-local"
            name="next_check_at"
            defaultValue={toLocalDateTime(initial.next_check_at)}
          />
          <small className="muted">
            {t(
              '一次性安排，按当前时区保存。未来的手动安排不会被提前检查覆盖；到期后恢复重复间隔。留空立即检查。',
              'One-time date in your time zone. Early care keeps this future date; after it is due, the recurring interval resumes. Blank checks now.',
            )}
          </small>
        </label>
      )}
      <AsyncState error={mutation.error} t={t} language={language} />
      <button
        type="submit"
        className="button primary"
        disabled={
          mutation.pending ||
          !!fileError || (speciesChanged && !confirmedSpecies) ||
          !nickname.trim() ||
          !location.trim()
        }
      >
        {mutation.pending ? t('正在保存…', 'Saving…') : submitLabel}
      </button>
    </form>
  )
}
