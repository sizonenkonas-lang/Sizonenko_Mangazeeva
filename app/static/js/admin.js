document.addEventListener('DOMContentLoaded', async () => {
    const tbody = document.getElementById('users-tbody');
    const token = localStorage.getItem('jwt_token');

    if (!tbody || !token) return;

    try {
        const response = await fetch('/api/users', {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        if (!response.ok) {
            throw new Error('Ошибка доступа');
        }

        const users = await response.json();

        // Очищаем таблицу
        tbody.innerHTML = '';

        // Отрисовываем пользователей
        users.forEach(u => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>${u.id}</td>
                <td><strong>${u.username}</strong></td>
                <td>${u.email}</td>
                <td><span class="role role-${u.role}">${u.role}</span></td>
            `;
            tbody.appendChild(tr);
        });

    } catch (error) {
        console.error(error);
        tbody.innerHTML = '<tr><td colspan="4" style="color: red;">Не удалось загрузить список пользователей.</td></tr>';
    }
});