import { useState, useRef } from 'react'
import Modal from './Modal'
import Icon from './Icon'
import AsyncState from './AsyncState'
import useMutation from '../hooks/useMutation'
import { localize } from '../data/formatters'

export default function CareReminder({
  plant,
  t,
  language,
  onClose,
  onRecord,
}) {
  const action = useRef(null)
  const [observation, setObservation] = useState('')
  const [confirmed, setConfirmed] = useState(false)
  const [notes, setNotes] = useState('')
  const [error, setError] = useState('')
  const mutation = useMutation()
  async function record(outcome) {
    // 必须先选择观察结果并确认已检查，才允许生成带时间的养护记录。
    if (!observation || !confirmed) {
      setError(
        t(
          '请先选择观察结果，并确认已检查植物。',
          'Choose an observation and confirm you checked the plant first.',
        ),
      )
      return
    }
    if (outcome === 'watered' && observation !== 'dry') {
      setError(
        t(
          '当前观察不支持直接浇水。请选“暂不需要”或“稍后检查”，或重新检查土壤。',
          'This observation does not support watering yet. Choose “Not needed” or “Check later”, or recheck the soil.',
        ),
      )
      return
    }
    const payload = JSON.stringify([outcome, observation, confirmed, notes])
    if (action.current?.payload !== payload) action.current = { payload, key: crypto.randomUUID() }
    await mutation.run(() => onRecord(plant, outcome, observation, confirmed, action.current.key, notes))
  }
  return (
    <Modal
      title={t('先检查，再决定', 'Check first. Then decide.')}
      t={t}
      onClose={onClose}
    >
      <p className="eyebrow">
        {plant.nickname} · {plant.species.scientific}
      </p>
      <div className="check-prompt">
        <span className="round-icon">
          <Icon name="leaf" size={26} />
        </span>
        <h3>{t('现在的植物，是什么状态？', 'How is your plant doing?')}</h3>
        <p>{localize(plant.species.check, language)}</p>
      </div>
      <fieldset className="observation-options" disabled={mutation.pending}>
        <legend>{t('你的观察', 'Your observation')}</legend>
        {[
          ['dry', '土壤偏干', 'Soil feels dry'],
          ['damp', '土壤仍湿', 'Soil is damp'],
          ['unsure', '暂不确定', 'Not sure yet'],
        ].map(([value, zh, en]) => (
          <label
            key={value}
            className={observation === value ? 'selected' : ''}
          >
            <input
              type="radio"
              name="observation"
              value={value}
              checked={observation === value}
              onChange={() => {
                setObservation(value)
                setError('')
              }}
            />
            {t(zh, en)}
          </label>
        ))}
      </fieldset>
      <label className="care-notes-field">{t('养护备注（可选）', 'Care notes (optional)')}<textarea aria-label={t('养护备注（可选）', 'Care notes (optional)')} aria-describedby={`care-notes-count-${plant.id}`} rows="3" maxLength={500} value={notes} disabled={mutation.pending} onChange={event => setNotes(event.target.value)} placeholder={t('例如：叶尖干枯、新叶生长、今天的其他观察…', 'e.g. Dry leaf tips, new growth, or other observations…')} /><small id={`care-notes-count-${plant.id}`}>{notes.length}/500</small></label>
      <label className="confirmation">
        <input
          type="checkbox"
          disabled={mutation.pending}
          checked={confirmed}
          onChange={(event) => {
            setConfirmed(event.target.checked)
            setError('')
          }}
        />
        {t(
          '我已实际检查土壤或叶片，不是仅凭提醒决定浇水。',
          'I checked the soil or leaves, rather than watering just because of a reminder.',
        )}
      </label>
      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
      <AsyncState error={mutation.error} t={t} language={language} />
      <div className="care-actions">
        <button
          className="button primary"
          disabled={mutation.pending}
          onClick={() => record('watered')}
        >
          <Icon name="drop" />
          {t('已浇水', 'Watered')}
        </button>
        <button
          className="button secondary"
          disabled={mutation.pending}
          onClick={() => record('skipped')}
        >
          <Icon name="check" />
          {t('暂不需要', 'Not needed')}
        </button>
        <button
          className="button secondary"
          disabled={mutation.pending}
          onClick={() => record('later')}
        >
          <Icon name="clock" />
          {t('稍后检查', 'Check later')}
        </button>
      </div>
      <p className="small-print">
        {t(
          '“稍后检查”将下次安排改为2小时后。其他结果保留未来的一次性日期，否则按重复间隔安排（默认24小时）。仅网页内提醒。',
          'Check later sets the next check to 2 hours from now. Other outcomes keep a future one-time date; otherwise they use the recurring interval (default 24 hours). In-app reminders only.',
        )}
      </p>
    </Modal>
  )
}
