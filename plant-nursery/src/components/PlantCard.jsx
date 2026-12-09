import SpeciesArt from './SpeciesArt'
import PlantImage from './PlantImage'
import Icon from './Icon'
import { displayName } from '../data/sharedCare'
import { localize } from '../data/formatters'

export default function PlantCard({
  plant,
  language,
  t,
  onClick,
  status,
  guide = false,
  collection = false,
  onRemind,
}) {
  const species = guide ? plant : plant.species
  const currentStatus = status || plant.check_status
  const caretakers = plant.caretakers || []
  const sharedPeople = plant.can_edit ? caretakers : [plant.owner]
  const sharedNames = sharedPeople.map(displayName)
  const sharedSummary = sharedNames[0] + (sharedNames.length > 1
    ? t(' + ' + (sharedNames.length - 1) + ' 位', ' + ' + (sharedNames.length - 1) + (sharedNames.length === 2 ? ' other' : ' others')) : '')
  const content = (
    <>
      <div className="plant-card-image" style={{ background: species.color }}>
        <span
          className={`plant-badge ${['due', 'overdue'].includes(currentStatus) ? 'amber' : ''}`}
        >
          {guide
            ? localize(species.difficulty, language)
            : currentStatus === 'overdue'
              ? t('已逾期', 'Overdue')
              : currentStatus === 'due'
                ? t('今日待检查', 'Due today')
                : t('即将检查', 'Upcoming')}
        </span>
        {guide ? (
          <SpeciesArt scientific={species.scientific} type={species.type} />
        ) : (
          <PlantImage plant={plant} />
        )}
        <span className="plant-open">
          <Icon name="arrow" size={17} />
        </span>
      </div>
      <div className="plant-card-copy">
        <h3 title={guide ? localize(species.name, language) : plant.nickname}>
          {guide ? localize(species.name, language) : plant.nickname}
        </h3>
        <p className="scientific">
          {guide
            ? species.scientific
            : localize(species.name, language) + ' · ' + species.scientific}
        </p>
        <div className="plant-meta" title={guide ? localize(species.light, language) : plant.location}>
          <Icon name={guide ? 'sun' : 'location'} size={15} />
          {guide ? localize(species.light, language) : plant.location}
        </div>
        {!collection && !guide && !plant.can_edit && (
          <p className="small-print">
            {t('主人', 'Owner')}: {plant.owner.nickname}
          </p>
        )}
      </div>
    </>
  )
  if (!collection) {
    return <button className="plant-card" onClick={() => onClick(plant)}>{content}</button>
  }
  return (
    <article className="plant-card collection-card" data-plant-id={plant.id}>
      <button
        className="plant-card-main"
        onClick={() => onClick(plant)}
        aria-label={t('查看植物', 'View plant') + ': ' + plant.nickname}
      >
        {content}
      </button>
      {!!sharedPeople.length && (
        <div className="shared-care-row">
          {plant.can_edit ? (
            <button
              type="button"
              className="shared-care-identity"
              onClick={() => onRemind(plant)}
              title={sharedNames.join(', ')}
              aria-label={t('查看代管者：', 'View caretakers: ') + sharedNames.join(', ')}
            >
              <Icon name="friends" size={14} />
              <span><small>{t('代管者', 'Caretaker')}</small><span className="shared-care-name">{sharedSummary}</span></span>
            </button>
          ) : (
            <div className="shared-care-identity" title={displayName(plant.owner)}>
              <Icon name="friends" size={14} />
              <span><small>{t('主人', 'Owner')}</small><span className="shared-care-name">{displayName(plant.owner)}</span></span>
            </div>
          )}
          {plant.can_remind_friend && onRemind && (
            <button
              type="button"
              className="icon-button plant-reminder-button"
              title={t('提醒好友检查', 'Remind a friend to check')}
              aria-label={t('提醒好友检查', 'Remind a friend to check')}
              onClick={event => { event.stopPropagation(); onRemind(plant) }}
            >
              <Icon name="bell" size={20} />
            </button>
          )}
        </div>
      )}
    </article>
  )
}
