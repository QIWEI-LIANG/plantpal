import { useState } from 'react'
import Icon from './Icon'
import AsyncState from './AsyncState'
import useMutation from '../hooks/useMutation'
import { api } from '../services/api'
import { formatTime, toLocalDateTime } from '../data/formatters'

export default function ScheduleCard({ plant, t, language, onSaved }) {
  const [editing, setEditing] = useState(false)
  const [date, setDate] = useState('')
  const [hour, setHour] = useState('00')
  const [minute, setMinute] = useState('00')
  const draft = `${date}T${hour}:${minute}`
  const [localError, setLocalError] = useState('')
  const [saved, setSaved] = useState(false)
  const mutation = useMutation()
  const status = plant.check_status === 'overdue'
    ? t('已逾期', 'Overdue') : plant.check_status === 'due'
      ? t('今日待检查', 'Due today') : t('即将检查', 'Upcoming')

  async function submit(event) {
    event.preventDefault()
    setSaved(false)
    const localTime = new Date(draft)
    if (!Number.isFinite(localTime.getTime()) || toLocalDateTime(localTime) !== draft) {
      setLocalError(t('这个本地时间无效，请选择其他时间。', 'This local time is not valid. Choose another time.'))
      return
    }
    setLocalError('')
    const result = await mutation.run(() => api('/plants/' + plant.id + '/', {
      method: 'PATCH', body: { next_check_at: localTime.toISOString() },
    }))
    if (result.ok) {
      onSaved(result.data)
      setEditing(false)
      setSaved(true)
    }
  }

  return (
    <section className="schedule-card" aria-label={t('下次养护检查', 'Next care check')}>
      <div className="schedule-heading"><span className="round-icon"><Icon name="calendar" size={26} /></span><h3>{t('下次养护检查', 'Next care check')}</h3><span className="tag amber">{status}</span></div>
      <time className="schedule-date" dateTime={plant.next_check_at}>{formatTime(plant.next_check_at, language)}</time>
      <p className="small-print">{t('检查植物后再决定是否浇水。手动日期是一次性安排，不改变重复检查偏好。', 'Inspect before deciding to water. A manual date is a one-time override; your recurring preference stays unchanged.')}</p>
      {plant.can_edit && !editing && <button className="button secondary" onClick={() => { const local = toLocalDateTime(plant.next_check_at); setDate(local.slice(0, 10)); setHour(local.slice(11, 13)); setMinute(local.slice(14, 16)); setSaved(false); setLocalError(''); setEditing(true) }}>{t('修改检查时间', 'Change check time')}</button>}
      {plant.can_edit && editing && <form className="stack-form schedule-form" onSubmit={submit}>
        <fieldset className="schedule-parts" disabled={mutation.pending}>
          <legend>{t('新的检查时间（当前时区，24小时制）', 'New check time (local time zone, 24-hour clock)')}</legend>
          <label>{t('日期', 'Date')}<input autoFocus type="date" required value={date} onChange={event => setDate(event.target.value)} /></label>
          <label>{t('小时', 'Hour')}<select aria-label={t('小时', 'Hour')} value={hour} onChange={event => setHour(event.target.value)}>{Array.from({ length: 24 }, (_, n) => String(n).padStart(2, '0')).map(value => <option key={value} value={value}>{value}</option>)}</select></label>
          <label>{t('分钟', 'Minute')}<select aria-label={t('分钟', 'Minute')} value={minute} onChange={event => setMinute(event.target.value)}>{Array.from({ length: 60 }, (_, n) => String(n).padStart(2, '0')).map(value => <option key={value} value={value}>{value}</option>)}</select></label>
        </fieldset>
        {localError && <p className="form-error" role="alert">{localError}</p>}
        <AsyncState error={mutation.error} t={t} language={language} />
        <div className="row-actions"><button className="button primary" disabled={mutation.pending || !date}>{mutation.pending ? t('正在保存…', 'Saving…') : t('独立保存', 'Save check time')}</button><button type="button" className="button secondary" disabled={mutation.pending} onClick={() => { setEditing(false); setSaved(false) }}>{t('取消', 'Cancel')}</button></div>
        {mutation.pending && <p role="status">{t('正在保存检查时间…', 'Saving check time…')}</p>}
      </form>}
      {saved && <p className="notice" role="status">{t('检查时间已保存。', 'Check time saved.')}</p>}
    </section>
  )
}
