import { useState, useRef } from 'react'
import Modal from './Modal'
import AsyncState from './AsyncState'
import useApiResource from '../hooks/useApiResource'
import useMutation from '../hooks/useMutation'
import { api } from '../services/api'
import { displayName } from '../data/sharedCare'

export default function FriendReminder({ plant, t, language, onClose, onSetup }) {
  const resource = useApiResource('/plants/' + plant.id + '/reminder-recipients/', { poll: 15000 })
  const mutation = useMutation()
  const [recipient, setRecipient] = useState('')
  const [sent, setSent] = useState(false)
  const action = useRef(null)
  const recipients = resource.data || []
  const selected = recipients.some(user => String(user.id) === recipient)
    ? recipient : (recipients.length === 1 ? String(recipients[0].id) : '')
  const selectedUser = recipients.find(user => String(user.id) === selected)
  return <Modal title={t('提醒好友检查', 'Remind a friend')} t={t} onClose={onClose} className="compact-dialog">
    <p>{plant.nickname} · {t('仅提醒对方检查，不会浇水、完成养护或改变安排。', 'Ask them to inspect. This does not water, complete care or change the schedule.')}</p>
    <AsyncState {...resource} onRetry={resource.reload} t={t} language={language} />
    {plant.can_edit && recipients.length > 1 && <ul className="reminder-people" aria-label={t('有效代管者', 'Active caretakers')}>{recipients.map(user => <li key={user.id}>{displayName(user)} (@{user.username})</li>)}</ul>}
    {plant.can_edit && !!recipients.length && <label>{t('接收人', 'Recipient')}<select aria-label={t('接收人', 'Recipient')} value={selected} disabled={mutation.pending || sent} onChange={e => setRecipient(e.target.value)}><option value="">{t('选择接收人', 'Choose a recipient')}</option>{recipients.map(u => <option key={u.id} value={u.id}>{displayName(u)} (@{u.username})</option>)}</select></label>}
    {selectedUser && <p className="reminder-confirmation">{t('确认提醒：', 'Confirm reminder: ')}<strong>{plant.nickname}</strong> → <strong>{displayName(selectedUser)}</strong> (@{selectedUser.username})</p>}
    {!resource.loading && !resource.error && !recipients.length && <p className="notice">{t('没有有效的逐盆代管授权。', 'No active shared-care grant for this plant.')}{plant.can_edit && <button className="text-button" onClick={onSetup}>{t('设置代管', 'Set up shared care')}</button>}</p>}
    <AsyncState error={mutation.error} t={t} language={language} />
    <button className="button primary" disabled={!selected || mutation.pending || sent} onClick={async () => {
      if (action.current?.recipient !== selected) action.current = { recipient: selected, key: crypto.randomUUID() }
      const result = await mutation.run(() => api('/notifications/', { method: 'POST', body: { plant: plant.id, recipient: Number(selected), request_id: action.current.key } }))
      if (result.ok) setSent(true)
    }}>{mutation.pending ? t('正在发送…', 'Sending…') : t('发送提醒', 'Send reminder')}</button>
    {sent && <p className="notice" role="status">{t('站内提醒已发送。相同好友和植物5分钟内无需重复提醒。', 'In-app reminder sent. No need to remind this friend about this plant again within 5 minutes.')}</p>}
  </Modal>
}
