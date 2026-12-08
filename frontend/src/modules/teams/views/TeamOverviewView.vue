<template>
    <div class="overview-tab">
      <h3 class="table-title">Состав команды · роль студента выбирает Куратор</h3>
  
      <table class="members-table">
        <thead>
          <tr>
            <th>Участник</th>
            <th>Роль</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Смирнова Е.</td>
            <td>Куратор проекта</td>
          </tr>
          
          <tr>
            <td>Иванов А.</td>
            <td class="role-cell">
              <select class="role-select">
                <option selected>Тимлид</option>
                <option>Студент</option>
              </select>
            </td>
          </tr>
  
          <tr>
            <td>Петрова М.</td>
            <td class="role-cell">
              <select class="role-select">
                <option>Студент</option>
                <option>Тимлид</option>
              </select>
            </td>
          </tr>
          <tr>
            <td>Козлов Д.</td>
            <td class="role-cell">
              <select class="role-select">
                <option>Студент</option>
                <option>Тимлид</option>
              </select>
            </td>
          </tr>
        </tbody>
      </table>
  
      <p class="footer-hint">Выберите вкладку, чтобы открыть бэклог, канбан-доску или протоколы</p>
    </div>
  </template>
  
  <style scoped>
  .overview-tab { padding: 10px 0; }
  .table-title { font-size: 14px; color: #536B43; font-weight: bold; margin: 0 0 15px 0; }
  
  .members-table { width: 100%; border-collapse: collapse; margin-bottom: 20px; border: 1px solid #ccc; }
  .members-table th, .members-table td { border: 1px solid #ccc; padding: 10px 15px; text-align: left; color: #333; font-size: 14px; }
  .members-table th { background-color: #eee; font-weight: bold; }
  
  .role-cell { display: flex; justify-content: space-between; align-items: center; }
  .role-select { 
    width: 100%; 
    background: transparent; 
    border: none; 
    font-size: 14px; 
    color: #333; 
    outline: none; 
    cursor: pointer; 
  }
  
  .footer-hint { font-size: 13px; color: #888; margin-top: 15px; }
  </style>