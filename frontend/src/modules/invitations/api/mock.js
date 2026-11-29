export async function registerByInvite(token, data) {
  await new Promise((r) => setTimeout(r, 700))
  if (data.login === 'admin') {
    throw new Error('Такой логин уже занят')
  }
  console.log('Отправили:', token, data)
}


export async function getInvite(token) {
  await new Promise((r) => setTimeout(r, 500))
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
  await new Promise((r) => setTimeout(r, 600))
  console.log('Приняли приглашение:', token)
}

export async function declineInvite(token) {
  await new Promise((r) => setTimeout(r, 600))
  console.log('Отклонили приглашение:', token)
}