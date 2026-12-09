import Icon from './Icon'
import { formatTime, observationText, outcomeText } from '../data/formatters'

export default function CareHistory({
  entries,
  t,
  language,
  showPlant = false,
  onUndo,
  onDelete,
}) {
  if (!entries.length)
    return (
      <p className="empty-state">
        {t(
          '还没有养护记录。完成一次检查后，记录会出现在这里。',
          'No care history yet. Complete a check to start your timeline.',
        )}
      </p>
    )
  return (
    <ol className="history-list">
      {entries.map((entry) => (
        <li key={entry.id} className={`history-entry ${entry.undone_at ? 'undone' : entry.outcome}`}>
          <span className={`history-icon ${entry.undone_at ? 'undone' : entry.outcome}`}>
            <Icon
              name={
                entry.outcome === 'watered'
                  ? 'drop'
                  : entry.outcome === 'later'
                    ? 'clock'
                    : 'check'
              }
              size={17}
            />
          </span>
          <div>
            <strong>
              {showPlant && (
                <>
                  {entry.plant_name} · {entry.plant_location} ·{' '}
                </>
              )}
              {entry.undone_at ? <><span className="tag">{t('已撤销', 'Undone')}</span> <span className="undone-outcome">{outcomeText(entry.outcome, language)}</span></> : outcomeText(entry.outcome, language)}
            </strong>
            <p>
              {observationText(entry.observation, language)} ·{' '}
              {entry.actor.nickname} (@{entry.actor.username})
              {entry.role === 'caretaker' && ` (${t('代管者', 'caretaker')})`}
            </p>
            {entry.notes && <p className="care-note">{entry.notes}</p>}
            {entry.undone_at && <p>{t('已撤销，原始记录保留', 'Undone; original record retained')} · {formatTime(entry.undone_at, language)} · {t('撤销者', 'Undone by')} {entry.undone_by_user ? `${entry.undone_by_user.nickname} (@${entry.undone_by_user.username})` : t('用户资料不可用', 'User details unavailable')}</p>}
            {entry.can_undo && onUndo && <button className="text-button" onClick={() => onUndo(entry)}>{t('撤销此记录', 'Undo this record')}</button>}
            {entry.can_delete && onDelete && <button className="text-button" onClick={() => onDelete(entry)}>{t('删除记录', 'Delete record')}</button>}
            <time dateTime={entry.timestamp}>
              {formatTime(entry.timestamp, language)}
            </time>
          </div>
        </li>
      ))}
    </ol>
  )
}
