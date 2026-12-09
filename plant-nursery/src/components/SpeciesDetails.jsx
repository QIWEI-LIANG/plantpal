import Modal from './Modal'
import SpeciesArt from './SpeciesArt'
import PlantForm from './PlantForm'
import Icon from './Icon'
import { localize } from '../data/formatters'
import { api } from '../services/api'

const careTopics = [
  ['soil', '土壤与排水', 'Soil and drainage'],
  ['temperature', '温度', 'Temperature'],
  ['humidity', '空气湿度', 'Humidity'],
  ['fertilization', '施肥', 'Feeding'],
  ['problems', '常见问题', 'Common problems'],
]

export default function SpeciesDetails({
  species,
  user,
  t,
  language,
  onClose,
  onCreated,
  onLogin,
  readOnly = false,
}) {
  const guide = species.tip?.guide
  return (
    <Modal
      title={localize(species.name, language)}
      t={t}
      onClose={onClose}
      className="plant-details"
    >
      <div className="detail-intro">
        <div className="detail-art" style={{ background: species.color }}>
          <SpeciesArt scientific={species.scientific} type={species.type} />
        </div>
        <div>
          <span className="tag">{localize(species.difficulty, language)}</span>
          <p className="scientific">{species.scientific}</p>
          <p>{localize(species.tip, language)}</p>
        </div>
      </div>
      <div className="detail-care-grid">
        <div>
          <Icon name="sun" />
          <h3>{t('光照', 'Light')}</h3>
          <p>{localize(species.light, language)}</p>
        </div>
        <div>
          <Icon name="drop" />
          <h3>{t('浇水前', 'Before watering')}</h3>
          <p>{localize(species.water, language)}</p>
        </div>
      </div>
      <p className="notice">{localize(species.check, language)}</p>
      {guide && (
        <>
          {guide.safety && (
            <p className="notice">
              <span>
                <strong>{t('儿童与宠物安全', 'Child and pet safety')}</strong>
                {' · '}{localize(guide.safety, language)}
              </span>
            </p>
          )}
          <details className="species-care-details">
            <summary>{t('更多养护信息与参考来源', 'More care details and references')}</summary>
            <dl>
              {careTopics.map(([key, zh, en]) =>
                guide[key] && (
                  <div key={key}>
                    <dt>{t(zh, en)}</dt>
                    <dd>{localize(guide[key], language)}</dd>
                  </div>
                ),
              )}
            </dl>
            {Array.isArray(guide.sources) && (
              <ul>
                {guide.sources.map((source) => (
                  <li key={source.url}>
                    <a href={source.url} target="_blank" rel="noreferrer">
                      {localize(source.label, language)}
                    </a>
                    {' · '}{t('查阅于', 'Accessed')} <time dateTime={source.accessed}>{source.accessed}</time>
                  </li>
                ))}
              </ul>
            )}
          </details>
        </>
      )}
      {!readOnly && <>
      <h3>{t('添加一盆植物', 'Add one plant')}</h3>
      <p className="small-print">
        {t(
          '同一品种可以添加多盆，每盆都有独立资料和养护记录。',
          'Add multiple pots of the same species. Each has its own profile and care history.',
        )}
      </p>
      {user ? (
        <PlantForm
          t={t}
          language={language}
          initial={{ nickname: localize(species.name, language) }}
          submitLabel={t('添加到我的植物', 'Add to my plants')}
          onSubmit={(body) => {
            if (body instanceof FormData) body.set('species', species.id)
            return api('/plants/', {
              method: 'POST',
              body:
                body instanceof FormData
                  ? body
                  : { ...body, species: species.id },
            })
          }}
          onSuccess={onCreated}
        />
      ) : (
        <button className="button primary" onClick={onLogin}>
          {t('登录后添加植物', 'Sign in to add a plant')}
        </button>
      )}
      </>}
    </Modal>
  )
}
