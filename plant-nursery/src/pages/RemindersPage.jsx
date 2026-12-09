import { useEffect } from 'react'
import PageHeading from '../components/PageHeading'
import PlantImage from '../components/PlantImage'
import HistoryPanel from '../components/HistoryPanel'
import Icon from '../components/Icon'
import { localize, formatTime } from '../data/formatters'

export default function RemindersPage({ t, language, myPlants, scope, section, onCare, refresh, historyState, setHistoryState }) {
  useEffect(() => {
    if (!section) return
    const frame = requestAnimationFrame(() => {
      const target = document.getElementById('care-' + section)
      target?.scrollIntoView({ block: 'start' })
      target?.focus({ preventScroll: true })
    })
    return () => cancelAnimationFrame(frame)
  }, [section, scope])

  // All counts and groups use the same server-classified collection snapshot.
  const byTime = (a, b) => new Date(a.next_check_at) - new Date(b.next_check_at)
  const overdue = myPlants.filter(plant => plant.check_status === 'overdue').sort(byTime)
  const due = myPlants.filter(plant => plant.check_status === 'due').sort(byTime)
  const upcoming = myPlants.filter(plant => plant.check_status === 'scheduled').sort(byTime)

  return (
    <>
      <PageHeading
        eyebrow="OBSERVE · DECIDE · RECORD"
        title={t('养护提醒', 'Care reminders')}
        description={t('先检查土壤和叶片，再决定如何养护。', 'Check soil and leaves before deciding on care.')}
      />
      <dl className="care-status-summary" aria-live="polite" aria-atomic="true" aria-label={t('检查状态摘要', 'Check status summary')}>
        {[
          ['overdue', t('已逾期', 'Overdue'), overdue.length],
          ['due', t('今日待检查', 'Due today'), due.length],
          ['scheduled', t('即将检查', 'Upcoming'), upcoming.length],
        ].map(([status, label, count]) => (
          <div key={status} data-status={status}><dt>{label}</dt><dd>{count}</dd></div>
        ))}
      </dl>

      {upcoming.length > 0 && <section className="panel scheduled-panel" data-care-category="scheduled">
        <h2>{t('即将检查', 'Upcoming')}</h2>
        {upcoming.map(plant => (
          <div className="scheduled-row" key={plant.id} data-plant-id={plant.id}>
            <span className="round-icon"><Icon name="clock" /></span>
            <div><strong>{plant.nickname} · {plant.location}</strong><p className="scheduled-time"><time dateTime={plant.next_check_at}>{formatTime(plant.next_check_at, language)}</time></p></div>
            <button className="button secondary" onClick={() => onCare(plant)}>{t('提前检查', 'Check early')}</button>
          </div>
        ))}
      </section>}

      <div id="care-pending" tabIndex={-1} aria-label={t('今日与逾期检查', 'Today’s and overdue checks')}>
        {!overdue.length && !due.length && <p className="notice care-caught-up"><Icon name="check" /><span>{t('今天没有需要检查或逾期的植物。', 'You’re all caught up. No checks today or overdue.')}</span></p>}
        {[
          ['overdue', overdue, t('已逾期', 'Overdue')],
          ['due', due, t('今日待检查', 'Due today')],
        ].filter(([, plants]) => plants.length > 0).map(([status, plants, title]) => (
          <section key={status} data-care-category={status}>
            <div className="section-heading"><h2>{title}</h2><span className="tag amber">{plants.length}</span></div>
            <div className="reminder-grid">
              {plants.map(plant => (
                <article className="panel reminder-card" key={plant.id} data-plant-id={plant.id}>
                  <div className="reminder-intro">
                    <span className="reminder-art" style={{ background: plant.species.color }}><PlantImage plant={plant} /></span>
                    <div><h3>{plant.nickname}</h3><p className="muted">{plant.location}</p><small className="muted"><time dateTime={plant.next_check_at}>{formatTime(plant.next_check_at, language)}</time></small></div>
                  </div>
                  <p>{localize(plant.species.check, language)}</p>
                  <button className="button primary full-width" onClick={() => onCare(plant)}>{t('开始检查', 'Start check')}<Icon name="arrow" size={17} /></button>
                </article>
              ))}
            </div>
          </section>
        ))}
      </div>

      <details className="care-policy">
        <summary>{t('检查安排说明', 'How check schedules work')}</summary>
        <p>{t(
          '按浏览器当地日历日分类：今天安排的检查都列入今日待检查，即使时间尚未到；早于今天为已逾期，明天起为即将检查。可在植物详情修改检查时间。重复间隔默认24小时，“稍后检查”延后2小时；提前检查保留未来的一次性安排。提醒仅在网页内显示，不代表需要自动浇水。',
          'Categories use your browser’s local calendar day: all checks scheduled today are Due today, including later appointments. Earlier dates are Overdue; dates after today are Upcoming. Change the date in plant details. The default recurring interval is 24 hours; Check later uses 2 hours. Early checks preserve a future one-time date. Reminders are in-app prompts to inspect, not automatic watering instructions.',
        )}</p>
      </details>
      <section id="care-history" tabIndex={-1} aria-label={t('养护历史', 'Care history')} className="panel care-history-panel">
        <HistoryPanel key={scope} scope={scope} t={t} language={language} onChanged={refresh} state={historyState} onState={setHistoryState} forceExpanded={section === 'history'} />
      </section>
    </>
  )
}
