import { useEffect, useState } from 'react'
import useNavigation, { navigate } from './hooks/useNavigation'
import useApiResource from './hooks/useApiResource'
import Modal from './components/Modal'
import PlantForm from './components/PlantForm'
import { formatTime } from './data/formatters'
import AppLayout from './components/AppLayout'
import AsyncState from './components/AsyncState'
import PlantDetails from './components/PlantDetails'
import SpeciesDetails from './components/SpeciesDetails'
import CareReminder from './components/CareReminder'
import HomePage from './pages/HomePage'
import MyPlantsPage from './pages/MyPlantsPage'
import GuidesPage from './pages/GuidesPage'
import RemindersPage from './pages/RemindersPage'
import IdentifyPage from './pages/IdentifyPage'
import FriendsPage from './pages/FriendsPage'
import ForumPage from './pages/ForumPage'
import SettingsPage from './pages/SettingsPage'
import AuthPage from './pages/AuthPage'
import NotificationsPage from './pages/NotificationsPage'
import useSession from './hooks/useSession'
import usePlantData from './hooks/usePlantData'
import { loadLanguage, saveLanguage } from './data/stateStorage'
import { api } from './services/api'

export default function App() {
  const session = useSession()
  const [language, setLanguage] = useState(loadLanguage)
  useEffect(() => {
    saveLanguage(language)
    document.documentElement.lang = language === 'zh' ? 'zh-CN' : 'en'
    document.title =
      language === 'zh'
        ? 'Plant Pal · 你的绿色日常'
        : 'Plant Pal · Your green everyday'
  }, [language])
  // 账户切换时卸载旧账户的页面与缓存，防止交叉显示上一位用户的数据。
  return (
    <PlantPalWorkspace
      key={session.user?.id || 'guest'}
      session={session}
      language={language}
      setLanguage={setLanguage}
    />
  )
}

function PlantPalWorkspace({ session, language, setLanguage }) {
  const { user } = session
  const route = useNavigation()
  const { page, view, plant: plantId } = route
  const guide = useApiResource(route.guide ? '/species/' + route.guide + '/' : null)
  const species = guide.data
  const setPage = (value, section = null) => navigate({ page: value, section, plant: null, guide: null, add: null })
  const setView = value => navigate({ view: value })
  const setPlantId = value => navigate({ plant: value })
  const setSpecies = value => navigate({ guide: value?.id || null })
  const [reminderPlant, setReminderPlant] = useState(null)
  const [toast, setToast] = useState('')
  const [historyState, setHistoryState] = useState({ expanded: false, search: '', date: '' })
  const [addOpen, setAddOpen] = useState(false)
  const data = usePlantData(user, view)
  const t = (zh, en) => (language === 'zh' ? zh : en)
  const duePlants = data.plants.filter(plant => plant.check_status !== 'scheduled').sort((a, b) => new Date(a.next_check_at) - new Date(b.next_check_at))

  useEffect(() => {
    if (!toast) return
    const timer = window.setTimeout(() => setToast(''), 12000)
    return () => window.clearTimeout(timer)
  }, [toast])

  function openCare(plant) {
    setReminderPlant(plant)
  }

  async function recordCare(plant, outcome, observation, confirmed, request_id, notes) {
    const result = await api('/plants/' + plant.id + '/care/', {
      method: 'POST',
      body: { outcome, observation, confirmed, request_id, notes },
    })
    data.refresh()
    setReminderPlant(null)
    setToast((result.log.undone_at ? t('此记录已撤销，未重复记录。下次检查：', 'This record was undone; no duplicate was added. Next check: ') : t('养护已记录。下次检查：', 'Care recorded. Next check: ')) + formatTime(result.plant.next_check_at, language))
  }

  const shared = {
    t,
    language,
    user,
    view,
    myPlants: data.plants,
    historyState, setHistoryState,
    duePlants,
    summary: data.summary,
    history: data.history,
    onPlant: (plant) => setPlantId(plant.id),
    onSpecies: setSpecies,
    onCare: openCare,
    onNavigate: setPage,
    onCustom: () => setAddOpen(true),
    notify: setToast,
    refresh: data.refresh,
  }
  const isPublic = ['guides', 'identify'].includes(page)
  const isCore = ['home', 'plants', 'reminders', 'auth'].includes(page)
  let content
  if (!isPublic && (session.loading || session.error)) {
    content = (
      <AsyncState
        loading={session.loading}
        error={session.error}
        onRetry={session.retry}
        t={t}
        language={language}
      />
    )
  } else if (!isPublic && !user) {
    content = (
      <AuthPage
        t={t}
        language={language}
        onAuthenticated={profile => {
          navigate({ page: route.guide ? 'guides' : route.custom ? 'plants' : page === 'auth' ? 'home' : page }, true)
          session.setUser(profile)
        }}
        onNavigate={setPage}
      />
    )
  } else if (isCore && (data.loading || data.error)) {
    content = (
      <AsyncState
        loading={data.loading}
        error={data.error}
        onRetry={data.refresh}
        t={t}
        language={language}
      />
    )
  } else {
    switch (page) {
      case 'plants':
        content = <MyPlantsPage {...shared} />
        break
      case 'guides':
        content = <GuidesPage {...shared} />
        break
      case 'reminders':
        content = <RemindersPage {...shared} scope={data.scope} section={route.section} />
        break
      case 'identify':
        content = <IdentifyPage {...shared} />
        break
      case 'friends':
        content = <FriendsPage {...shared} />
        break
      case 'forum':
        content = <ForumPage {...shared} />
        break
      case 'notifications':
        content = <NotificationsPage {...shared} />
        break
      case 'settings':
        content = (
          <SettingsPage
            {...shared}
            onProfile={session.setUser}
            onLoggedOut={() => { navigate({ page: 'home', plant: null, guide: null, add: null, view: 'owner' }, true); session.setUser(null) }}
          />
        )
        break
      default:
        content = <HomePage {...shared} />
    }
  }
  return (
    <AppLayout
      page={page}
      onNavigate={setPage}
      t={t}
      language={language}
      onLanguageChange={setLanguage}
      profile={user}
      dueCount={(data.summary?.due || 0) + (data.summary?.overdue || 0)}
      unreadCount={data.summary?.unread || 0}
      view={view}
      onViewChange={(value) => {
        setPlantId(null)
        setReminderPlant(null)
        setView(value)
      }}
    >
      {content}
      {addOpen && <Modal title={t('添加植物', 'Add a plant')} t={t} onClose={() => setAddOpen(false)} className="compact-dialog"><div className="creation-choices"><button className="button primary" onClick={() => { setAddOpen(false); setPage('identify') }}>{t('从照片识别', 'Identify from a photo')}</button><button className="button secondary" onClick={() => { setAddOpen(false); setPage('guides') }}>{t('选择目录品种', 'Choose from the catalog')}</button><button className="button secondary" onClick={() => { setAddOpen(false); navigate({ page: user ? 'plants' : 'auth', add: 'custom', guide: null, plant: null }) }}>{t('手动添加', 'Add manually')}</button><p className="small-print">{t('照片识别仅覆盖10种植物；手动添加不受识别范围限制。', 'Photo recognition covers ten species. Manual plant management is not limited to those species.')}</p></div></Modal>}
      {route.guide && page !== 'auth' && (guide.loading || guide.error) && <Modal title={t('养护指南', 'Care guide')} t={t} onClose={() => setSpecies(null)}><AsyncState {...guide} onRetry={guide.reload} t={t} language={language} /><button className="button secondary" onClick={() => setSpecies(null)}>{t('返回', 'Go back')}</button></Modal>}
      {route.custom && user && <Modal title={t('手动添加植物', 'Add a plant manually')} t={t} onClose={() => navigate({ add: null })}><PlantForm allowSpecies t={t} language={language} submitLabel={t('添加植物', 'Add plant')} onSubmit={body => api('/plants/', { method: 'POST', body })} onSuccess={() => { navigate({ page: 'plants', add: null, view: 'owner' }); data.refresh() }} /></Modal>}
      {species && page !== 'auth' && (
        <SpeciesDetails
          key={species.id}
          species={species}
          readOnly={Boolean(plantId)}
          user={user}
          t={t}
          language={language}
          onClose={() => setSpecies(null)}
          onLogin={() => {
            navigate({ page: 'auth' })
          }}
          onCreated={() => {
            setSpecies(null)
            setView('owner')
            setPage('plants')
            data.refresh()
            setToast(
              t(
                '已添加植物。',
                'Plant added.',
              ),
            )
          }}
        />
      )}
      {plantId && user && (
        <PlantDetails
          key={plantId}
          plantId={plantId}
          t={t}
          language={language}
          onClose={() => setPlantId(null)}
          onCare={openCare}
          onGuide={setSpecies}
          onNavigate={setPage}
          onChanged={data.refresh}
          onDeleted={() => {
            setPlantId(null)
            data.refresh()
            setToast(
              t(
                '这盆植物及其养护记录已删除。',
                'Plant and its care records deleted.',
              ),
            )
          }}
        />
      )}
      {reminderPlant && user && (
        <CareReminder
          plant={reminderPlant}
          t={t}
          language={language}
          onClose={() => setReminderPlant(null)}
          onRecord={recordCare}
        />
      )}
      {toast && (
        <div className="toast" role="status" aria-live="polite" aria-atomic="true">
          <span className="toast-check">✓</span>
          <span>{toast}</span>
          <button className="text-button" onClick={() => { setToast(''); setPage('reminders') }}>{t('查看记录 / 撤销', 'History / undo')}</button>
          <button
            className="icon-button"
            onClick={() => setToast('')}
            aria-label={t('关闭提示', 'Dismiss notification')}
          >
            ×
          </button>
        </div>
      )}
    </AppLayout>
  )
}
