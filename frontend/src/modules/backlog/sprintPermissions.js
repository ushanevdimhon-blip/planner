import { ref, computed, watch } from 'vue'
import { getProject } from '@/modules/projects/api'
import { roleInProject } from '@/core/roles'

export function useSprintTransferPermission(team, user) {
  const project = ref(null)

  watch(
    () => [team.value?.project_id, user.value?.id],
    async ([projectId, userId], _, onCleanup) => {
      let active = true
      onCleanup(() => { active = false })

      project.value = null

      if (!projectId || !userId) return

      try {
        const data = await getProject(projectId)

        if (active) {
          project.value = data
        }
      } catch {
        if (active) {
          project.value = null
        }
      }
    },
    { immediate: true }
  )

  return computed(() => {
    if (!user.value || !team.value) return false

    const member = team.value.members?.find(
      item => item.user_id === user.value.id
    )

    if (member?.role === 'teamlead') {
      return true
    }

    const role = roleInProject(project.value, user.value)

    return ['organizer', 'curator'].includes(role)
  })
}