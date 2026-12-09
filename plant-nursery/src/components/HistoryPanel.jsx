import { useState, useEffect } from 'react'
import useApiResource from '../hooks/useApiResource'
import Modal from './Modal'
import AsyncState from './AsyncState'
import CareHistory from './CareHistory'
import { api } from '../services/api'
import useMutation from '../hooks/useMutation'
import Pagination from './Pagination'

export default function HistoryPanel({ plantId, scope = 'all', t, language, onChanged, state, onState, forceExpanded = false }) {
  const [localState, setLocalState] = useState({ expanded: true, search: '', date: '' })
  const current = state || localState
  const setCurrent = onState || setLocalState
  useEffect(() => { if (forceExpanded) setCurrent(previous => ({ ...previous, expanded: true })) }, [forceExpanded, setCurrent])
  const changeFilter = values => { setPage(1); setCurrent(previous => ({ ...previous, ...values })) }
  const mutation = useMutation()
  const [deleteEntry, setDeleteEntry] = useState(null)
  const [feedback, setFeedback] = useState('')
  const [confirmId, setConfirmId] = useState(null)
  const [page, setPage] = useState(1)
  const history = useApiResource(
    '/care-logs/?scope=' +
      scope +
      '&page=' +
      page +
      (plantId ? '&plant=' + plantId : '') + '&search=' + encodeURIComponent(current.search) + '&date=' + encodeURIComponent(current.date),
    { poll: 15000 },
  )
  return (
    <section className="history-panel">
      <button className="text-button history-toggle" aria-expanded={current.expanded} aria-controls={`history-content-${plantId || scope}`} onClick={() => setCurrent(previous => ({ ...previous, expanded: !previous.expanded }))}>
        <span aria-hidden="true">{current.expanded ? '▾' : '▸'}</span> {plantId ? t('养护历史', 'Care history') : t('集中养护历史', 'All care history')} ({history.data?.total_visible ?? '…'})
      </button>
      {current.expanded && <div id={`history-content-${plantId || scope}`}>
      <div className="history-filters">
        <label>{t('搜索植物名称', 'Search plant names')}<input type="search" value={current.search} onChange={e => changeFilter({ search: e.target.value })} /></label>
        <label>{t('养护日期（当地时间）', 'Care date (local time)')}<input type="date" value={current.date} onChange={e => changeFilter({ date: e.target.value })} /></label>
        <button className="button secondary" onClick={() => changeFilter({ search: '', date: '' })}>{t('清除筛选', 'Clear filters')}</button>
      </div>
      {history.data && <p role="status">{history.data.count} {t('条匹配记录', history.data.count === 1 ? 'matching record' : 'matching records')}</p>}
      {history.data?.count === 0 && (current.search || current.date) && <p className="empty-state">{t('没有匹配的养护记录。试试其他名称或日期。', 'No matching care records. Try another name or date.')}</p>}
      <AsyncState
        {...history}
        onRetry={history.reload}
        t={t}
        language={language}
      />
      <p className="small-print">{t('15分钟内可撤销最新有效记录。保留原操作者和撤销痕迹；若之后手动调整了时间，则保留该安排。', 'Undo the latest active record within 15 minutes. Original attribution and undo trace remain; later manual schedule edits are preserved.')}</p>
      <AsyncState error={mutation.error} t={t} language={language} />
      {history.data && (
        <>
          {(history.data.count > 0 || (!current.search && !current.date)) && <CareHistory
            entries={history.data.results}
            t={t}
            language={language}
            showPlant={!plantId}
            onUndo={entry => { setFeedback(''); setConfirmId(entry.id) }}
            onDelete={entry => { setFeedback(''); setDeleteEntry(entry) }}
          />}
          {feedback && <p className="notice" role="status">{feedback}</p>}
          {deleteEntry && <Modal title={t('确认删除记录', 'Confirm record deletion')} t={t} className="confirm-dialog" onClose={() => { if (!mutation.pending) setDeleteEntry(null) }}><AsyncState error={mutation.error} t={t} language={language} /><div className="notice" role="group" aria-label={t('确认删除记录', 'Confirm record deletion')}><p>{t('从可见历史中删除这条已撤销记录？内部审计记录保留，不改变养护安排。', 'Remove this undone record from visible history? The internal audit remains; the care schedule will not change.')}</p><button className="button secondary" disabled={mutation.pending} onClick={() => setDeleteEntry(null)}>{t('取消', 'Cancel')}</button><button className="button danger" disabled={mutation.pending} onClick={async () => {
            const result = await mutation.run(() => api('/plants/' + deleteEntry.plant + '/care/' + deleteEntry.id + '/', { method: 'DELETE' }))
            if (result.ok) { setDeleteEntry(null); setPage(1); history.reload(); onChanged?.(); setFeedback(t('记录已从历史中删除。', 'Record removed from history.')) }
          }}>{mutation.pending ? t('正在删除…', 'Deleting…') : t('确认删除记录', 'Confirm delete record')}</button></div></Modal>}
          {confirmId && <div className="notice" role="group" aria-label={t('确认撤销', 'Confirm undo')}><p>{t('撤销此记录并在安全时恢复之前的检查时间？实际浇水无法撤回。', 'Undo this record and restore the prior schedule when safe? Actual watering cannot be reversed.')}</p><button className="button secondary" onClick={() => setConfirmId(null)}>{t('取消', 'Cancel')}</button><button className="button primary" disabled={mutation.pending} onClick={async () => {
            const entry = history.data.results.find(e => e.id === confirmId)
            const result = await mutation.run(() => api('/plants/' + entry.plant + '/care/' + entry.id + '/undo/', { method: 'POST' }))
            if (result.ok) { setConfirmId(null); history.reload(); onChanged?.() }
          }}>{t('确认撤销', 'Confirm undo')}</button></div>}
          <Pagination
            data={history.data}
            page={page}
            onChange={setPage}
            t={t}
          />
        </>
      )}
      </div>}
    </section>
  )
}
