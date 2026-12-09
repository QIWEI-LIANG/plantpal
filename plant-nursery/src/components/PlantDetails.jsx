import { useState } from 'react'
import Modal from './Modal'
import PlantImage from './PlantImage'
import ScheduleCard from './ScheduleCard'
import PlantForm from './PlantForm'
import PlantAccessPanel from './PlantAccessPanel'
import HistoryPanel from './HistoryPanel'
import AsyncState from './AsyncState'
import Icon from './Icon'
import useApiResource from '../hooks/useApiResource'
import useMutation from '../hooks/useMutation'
import { api } from '../services/api'
import { localize } from '../data/formatters'

export default function PlantDetails({
  plantId,
  language,
  t,
  onClose,
  onCare,
  onChanged,
  onDeleted,
  onGuide,
  onNavigate,
}) {
  const resource = useApiResource('/plants/' + plantId + '/', { poll: 15000 })
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [message, setMessage] = useState('')
  const deletion = useMutation()
  const plant = resource.data
  const formId = `plant-form-${plantId}`
  async function remove() {
    const result = await deletion.run(() =>
      api('/plants/' + plantId + '/', { method: 'DELETE' }),
    )
    if (result.ok) onDeleted()
  }
  return (
    <Modal
      title={plant?.nickname || t('植物详情', 'Plant details')}
      t={t}
      onClose={onClose}
      className="plant-details"
    >
      <AsyncState
        {...resource}
        onRetry={resource.reload}
        t={t}
        language={language}
      />
      {plant && (
        <>
          <div className="detail-intro plant-overview">
            <div
              className="detail-art"
              style={{ background: plant.species.color }}
            >
              <PlantImage plant={plant} />
            </div>
            <div>
              <span className="tag">
                {localize(plant.species.name, language)}
              </span>
              <p className="scientific">{plant.species.scientific}</p>
              <p>
                <Icon name="location" size={16} /> {plant.location}
              </p>
              <p className="muted">
                {t('主人', 'Owner')}: {plant.owner.nickname} (@
                {plant.owner.username})
              </p>
            </div>

          </div>
          <ScheduleCard plant={plant} t={t} language={language} onSaved={updated => { resource.update(updated); onChanged() }} />
          <div className="row-actions detail-primary-actions"><button className="button primary" onClick={() => onCare(plant)}>{t('开始检查', 'Start check')}</button>{!plant.is_custom && <button className="button secondary" onClick={() => onGuide(plant.species)}>{t('完整养护指南', 'Complete care guide')}</button>}</div>
          {/* 角色来自服务端权限；代管者只读主人说明，写接口仍会再次验证权限。 */}
          {plant.can_edit ? (
            <>
              <h3>{t('编辑这盆植物', 'Edit this plant')}</h3>
              <PlantForm
                allowSpecies
                formId={formId}
                showSchedule={false}
                initial={plant}
                t={t}
                language={language}
                submitLabel={t('保存植物资料', 'Save plant details')}
                onSubmit={(body) =>
                  api('/plants/' + plant.id + '/', { method: 'PATCH', body })
                }
                onSuccess={() => {
                  resource.reload()
                  onChanged()
                  setMessage(t('植物资料已保存。', 'Plant details saved.'))
                }}
              />
            </>
          ) : (
            <>
              <h3>{t('主人说明', 'Owner instructions')}</h3>
              <p className="owner-note">
                {plant.owner_notes ||
                  t(
                    '主人还没有填写说明，不确定时请联系主人。',
                    'No instructions yet. Contact the owner if unsure.',
                  )}
              </p>
            </>
          )}
          {message && (
            <p className="notice" role="status">
              {message}
            </p>
          )}
          {plant.is_custom && <p className="notice">{t('自定义植物暂无专属指南，请按主人说明观察。', 'No species-specific guide for this custom plant. Follow owner instructions.')}</p>}
          {plant.can_edit && <button className="text-button" onClick={() => onNavigate('friends')}>{t('先添加好友，再在下方授权代管', 'Add a friend, then grant plant access below')}</button>}
          <HistoryPanel plantId={plant.id} t={t} language={language} onChanged={onChanged} />
          {plant.can_edit && (
            <PlantAccessPanel plantId={plant.id} t={t} language={language} onChanged={onChanged} />
          )}
          {plant.can_edit && <details className="destructive-actions"><summary>{t('删除与其他操作', 'Destructive actions')}</summary><p className="small-print">{t('删除将永久移除这盆植物、历史和授权。', 'Deletion permanently removes this pot, history and access grants.')}</p>              {plant.can_edit && (
                <button
                  type="button"
                  className="button danger-outline"
                  onClick={() => setConfirmDelete(true)}
                >
                  {t('删除植物', 'Delete plant')}
                </button>
              )}
</details>}
        </>
      )}
      {confirmDelete && plant?.can_edit && (
        <Modal
          title={t('确定删除这盆植物？', 'Delete this plant?')}
          t={t}
          className="confirm-dialog"
          onClose={() => {
            if (!deletion.pending) setConfirmDelete(false)
          }}
        >
          <p>
            {t(
              `删除“${plant.nickname}”后，它的养护历史和代管授权也会删除，无法撤销。`,
              `Deleting “${plant.nickname}” also removes its care history and access grants. This cannot be undone.`,
            )}
          </p>
          <AsyncState error={deletion.error} t={t} language={language} />
          <div className="care-actions">
            <button
              className="button secondary"
              disabled={deletion.pending}
              onClick={() => setConfirmDelete(false)}
            >
              {t('取消', 'Cancel')}
            </button>
            <button
              className="button danger"
              disabled={deletion.pending}
              onClick={remove}
            >
              {deletion.pending
                ? t('正在删除…', 'Deleting…')
                : t('确认删除', 'Confirm deletion')}
            </button>
          </div>
        </Modal>
      )}
    </Modal>
  )
}
