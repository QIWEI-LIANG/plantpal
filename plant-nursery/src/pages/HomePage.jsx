import PageHeading from '../components/PageHeading'
import PlantCard from '../components/PlantCard'
import PlantArt from '../components/PlantArt'
import PlantImage from '../components/PlantImage'
import CareHistory from '../components/CareHistory'
import { formatTime } from '../data/formatters'
import Icon from '../components/Icon'

export default function HomePage({
  t,
  language,
  user,
  summary,
  history,
  myPlants,
  duePlants,
  onNavigate,
  onCustom,
  onPlant,
  onCare,
}) {
  const todayCount = myPlants.filter(plant => plant.check_status === 'due').length
  const overdueCount = myPlants.filter(plant => plant.check_status === 'overdue').length
  const date = new Intl.DateTimeFormat(language === 'zh' ? 'zh-CN' : 'en-GB', {
    month: 'long',
    day: 'numeric',
    weekday: 'long',
  }).format(new Date())
  return (
    <>
      <PageHeading
        eyebrow={date}
        title={t(`你好，${user.nickname} ☀`, `Hello, ${user.nickname} ☀`)}
        description={t(
          '给生活一点绿，也给自己一点慢下来的时间。',
          'A little green in your day. A little room to slow down.',
        )}
        action={
          <button
            className="button secondary"
            onClick={onCustom}
          >
            <Icon name="plus" />
            {t('添加植物', 'Add a plant')}
      </button>
        }
      />
      <section className="panel priority-care"><h2>{t('今日养护提醒', 'Today’s care reminder')}</h2><p>{t(`今天 ${todayCount} 盆需要检查，${overdueCount} 盆已逾期。`, `${todayCount} ${todayCount === 1 ? 'plant' : 'plants'} to check today; ${overdueCount} overdue.`)}</p>
        {duePlants.slice(0,5).map(p => <article key={p.id} className="care-task-row"><div><strong>{p.nickname}</strong><p><span className="tag">{p.check_status === 'overdue' ? t('已逾期', 'Overdue') : p.check_status === 'due' ? t('今日待检查', 'Due today') : t('已安排', 'Upcoming')}</span> <time dateTime={p.next_check_at}>{formatTime(p.next_check_at, language)}</time></p></div><button className="button secondary" onClick={() => onCare(p)}>{t('开始检查', 'Start check')}</button></article>)}
        {!duePlants.length && <p>{t('今天暂无需要关注的植物。', 'All caught up for today.')}</p>}
        <button className="text-button" onClick={() => onNavigate('reminders')}>{t('查看全部任务', 'View all care tasks')}</button>
      </section>
      <section className="garden-hero">
        <div className="hero-copy">
          <span className="hero-label">
            <span /> YOUR LITTLE GREEN WORLD
          </span>
          <h2>
            {t('照顾植物，', 'Small moments,')}
            <br />
            {t('也是照顾日常。', 'beautiful growth.')}
          </h2>
          <p>
            {t(
              '一片新叶，一次观察。让 Plant Pal 陪你把养护变成轻松的小习惯。',
              'One new leaf, one thoughtful check. Make plant care a simple, happy part of your everyday.',
            )}
          </p>
          <button
            className="button primary"
            onClick={() => onNavigate('reminders')}
          >
            {t('看看今天的养护', 'Today’s care check')}
            <Icon name="arrow" size={18} />
          </button>
        </div>
        <div className="hero-illustration">
          <div className="hero-circle" />
          <span className="hero-spark spark-one">✧</span>
          <span className="hero-spark spark-two">✦</span>
          <PlantArt type="split" className="hero-main-plant" />
          <PlantArt type="sword" className="hero-small-plant" />
          <span className="hero-art-label">
            <Icon name="leaf" size={14} /> GROW AT YOUR OWN PACE
          </span>
        </div>
      </section>
      <div className="stats-grid">
        <button className="stat-card" onClick={() => onNavigate('plants')} aria-label={`${t('我的植物', 'My plants')}: ${myPlants.length}`}>
          <span className="stat-icon sage">
            <Icon name="plant" size={23} />
          </span>
          <div>
            <span>{t('我的植物', 'My plants')}</span>
            <strong>
              {myPlants.length}
              <small>{t('株绿色伙伴', 'green companions')}</small>
            </strong>
          </div>
          <Icon name="arrow" size={17} />
        </button>
        <button className="stat-card" onClick={() => onNavigate('reminders', 'pending')} aria-label={`${t('今日与逾期', 'Today & overdue')}: ${duePlants.length}`}>
          <span className="stat-icon peach">
            <Icon name="drop" size={23} />
          </span>
          <div>
            <span>{t('今日与逾期', 'Today & overdue')}</span>
            <strong>
              {duePlants.length}
              <small>{t('先观察，再决定', 'observe before watering')}</small>
            </strong>
          </div>
          <Icon name="arrow" size={17} />
        </button>
        <button className="stat-card" onClick={() => onNavigate('reminders', 'history')} aria-label={`${t('养护足迹', 'Care history')}: ${summary.history}`}>
          <span className="stat-icon cream">
            <Icon name="check" size={23} />
          </span>
          <div>
            <span>{t('养护足迹', 'Care history')}</span>
            <strong>
              {summary.history}
              <small>{t('条带时间的记录', 'timestamped entries')}</small>
            </strong>
          </div>
          <Icon name="arrow" size={17} />
        </button>
      </div>
      <div className="home-columns">
        <div>
          <div className="section-heading">
            <div>
              <h2>{t('我的绿色伙伴', 'Your leafy companions')}</h2>
              <p className="muted">
                {t(
                  '每一株，都有自己的生长节奏。',
                  'Each one grows at its own pace.',
                )}
              </p>
            </div>
            <button
              className="text-button"
              onClick={() => onNavigate('plants')}
            >
              {t('查看全部', 'View all')}
              <Icon name="arrow" size={16} />
            </button>
          </div>
          {!myPlants.length && (
            <p className="empty-state">
              {t(
                '这里还没有植物。从指南添加第一盆，或等待主人授权代管。',
                'No plants here yet. Add your first plant from a guide, or wait for a care invitation.',
              )}
            </p>
          )}
          <div className="plant-grid home-plant-grid">
            {myPlants.slice(0, 4).map((plant) => (
              <PlantCard
                key={plant.id}
                plant={plant}
                t={t}
                language={language}
                onClick={onPlant}
                status={
                  duePlants.some((due) => due.id === plant.id)
                    ? plant.check_status
                    : 'scheduled'
                }
              />
            ))}
          </div>
          <button
            type="button"
            className="discover-banner"
            onClick={() => onNavigate('identify')}
          >
            <div className="discover-icon">
              <Icon name="scan" size={27} />
            </div>
            <div>
              <h3>{t('遇见一株不认识的植物？', 'Meet a new leafy friend?')}</h3>
              <p>
                {t(
                  '启用识别后，可用本地 AI 根据照片查找品种建议，也可以手动浏览养护指南。',
                  'Try local AI species suggestions when recognition is enabled, or browse the plant guides.',
                )}
              </p>
            </div>
            <span className="icon-button" aria-hidden="true">
              <Icon name="arrow" />
            </span>
          </button>
        </div>
        <aside className="home-right">
          <section className="panel daily-panel">
            <div className="section-heading">
              <h2>{t('今日小检查', 'A little check-in')}</h2>
              <span className="tag amber">
                {duePlants.length} {t('今日与逾期', 'today or overdue')}
              </span>
            </div>
            <p className="muted">
              {t(
                '提醒你观察，不是催你浇水。',
                'A nudge to observe, before you water.',
              )}
            </p>
            {duePlants.length ? (
              duePlants.slice(0, 3).map((plant) => (
                <button
                  className="daily-care-item"
                  key={plant.id}
                  onClick={() => onCare(plant)}
                >
                  <span
                    className="mini-art"
                    style={{ background: plant.species.color }}
                  >
                    <PlantImage plant={plant} />
                  </span>
                  <span>
                    <strong>{plant.nickname}</strong>
                    <small>{t('检查土壤和叶片', 'Check soil & leaves')}</small>
                  </span>
                  <Icon name="arrow" size={18} />
                </button>
              ))
            ) : (
              <div className="all-done">
                <Icon name="check" size={25} />
                <p>
                  {t(
                    '当前检查已完成，慢慢生长吧。',
                    'All caught up. Let them grow.',
                  )}
                </p>
              </div>
            )}
            <button
              className="text-button"
              onClick={() => onNavigate('reminders')}
            >
              {t('查看所有提醒', 'All care reminders')}
              <Icon name="arrow" size={16} />
            </button>
          </section>
          <section className="panel recent-panel">
            <div className="section-heading">
              <h2>{t('最近养护', 'Recent care')}</h2>
              <Icon name="clock" size={18} />
            </div>
            <CareHistory
              entries={history}
              t={t}
              language={language}
              showPlant
            />
          </section>
          <div className="little-note">
            <Icon name="sun" size={24} />
            <p>
              {t(
                '不必每一天都做很多。仔细看一眼，也是一种照顾。',
                'You don’t have to do a lot every day. A thoughtful look is care, too.',
              )}
            </p>
            <span>THE PLANT PAL NOTE</span>
          </div>
        </aside>
      </div>
    </>
  )
}
