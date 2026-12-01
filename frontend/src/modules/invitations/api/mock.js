const delay = (ms) => new Promise((r) => setTimeout(r, ms))

export async function registerByInvite(token, data) {
  await delay(700)
  if (data.login === 'admin') {
    throw new Error('Такой логин уже занят')
  }
  console.log('Отправили:', token, data)
  // Бэкенд сразу возвращает токен, поэтому после регистрации отдельный вход не нужен
  return { access_token: 'mock-token', token_type: 'bearer', expires_in: 900 }
}

// Чтобы проверить разные состояния страницы, открывайте её с разными токенами:
//   /invite/test-token  — обычное приглашение
//   /invite/expired     — «Срок ссылки истёк»
//   /invite/full        — «Мест нет»
//   /invite/member      — «Вы уже состоите в команде»
export async function getInvite(token) {
  await delay(500)
  if (token === 'expired') throw new Error('Срок ссылки истёк')
  if (token === 'full') throw new Error('Мест нет')
  if (token === 'member') throw new Error('Вы уже состоите в команде')
  return {
    project: 'Планировщик',
    team: 'Команда 1',
    curator: 'Смирнова Е.',
    members: ['Иванов А.', 'Петрова М.', 'Козлов Д.'],
    member_limit: 5,
  }
}

export async function acceptInvite(token) {
  await delay(600)
  console.log('Приняли приглашение:', token)
}

export async function declineInvite(token) {
  await delay(600)
  console.log('Отклонили приглашение:', token)
}
