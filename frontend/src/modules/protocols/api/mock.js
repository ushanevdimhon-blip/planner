const protocols = [
    { id: 1, date: '10.12.2026', topic: 'Планирование спринта 1', tasks_count: 3 },
    { id: 2, date: '12.12.2026', topic: 'Ретроспектива команды', tasks_count: 0 }
]

export async function getProtocols(teamId) {
    await new Promise((r) => setTimeout(r, 200))
    return protocols
}

export async function getProtocol(id) {
    await new Promise((r) => setTimeout(r, 200))
    return {
        id: Number(id),
        date: '10.12.2026',
        participants: ['Иванов А.', 'Петрова М.', 'Козлов Д.'],
        current_issues: 'Обсудили распределение задач...',
        conclusions: 'Основные риски — сроки...',
        decisions: [
            { id: 1, text: 'Закрыть задачу по авторизации до пятницы' }
        ]
    }
}

export async function updateProtocol(id, data) {
    await new Promise((r) => setTimeout(r, 200))
    return {...data, id }
}

export async function createTaskFromDecision(protocolId, decisionText) {
    await new Promise((r) => setTimeout(r, 200))
    return { id: Date.now(), title: decisionText, tag: 'из протокола' }
}