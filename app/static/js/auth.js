document.addEventListener('DOMContentLoaded', () => {
    const token = localStorage.getItem('jwt_token');

    // Элементы в шапке сайта
    const authNav = document.getElementById('auth-nav');
    const loginBtn = document.getElementById('login-nav-btn');
    const logoutBtn = document.getElementById('logout-btn');
    const userInfo = document.getElementById('user-info');
    const adminLink = document.getElementById('admin-link');

    // Проверка, на какой странице мы находимся
    const currentPath = window.location.pathname;

    // Если токена нет (пользователь не авторизован)
    if (!token) {
        if (loginBtn) loginBtn.style.display = 'inline-block';
        if (authNav) authNav.style.display = 'none';

        // Если пытаемся зайти на закрытые страницы без токена — кидаем на логин
        if (currentPath === '/dashboard' || currentPath === '/admin') {
            window.location.href = '/login';
        }
        return;
    }

    // Если токен есть — расшифровываем его, чтобы узнать роль и имя
    try {
        const payload = JSON.parse(atob(token.split('.')[1])); // Расшифровка JWT
        const now = Math.floor(Date.now() / 1000);

        // Проверяем, не истек ли срок действия токена
        if (payload.exp && payload.exp < now) {
            localStorage.removeItem('jwt_token');
            window.location.href = '/login';
            return;
        }

        // Настраиваем шапку для авторизованного пользователя
        if (loginBtn) loginBtn.style.display = 'none';
        if (authNav) authNav.style.display = 'flex';

        // Показываем имя пользователя и его роль
        if (userInfo) userInfo.innerHTML = `Пользователь <em>(${payload.role})</em>`;

        // Если роль — admin, показываем ссылку на админку
        if (payload.role === 'admin' && adminLink) {
            adminLink.style.display = 'inline-block';
        }

        // Если воркер пытается зайти в админку, выкидываем его на доску
        if (currentPath === '/admin' && payload.role !== 'admin') {
            window.location.href = '/dashboard';
        }

    } catch (e) {
        console.error("Ошибка чтения JWT-токена", e);
        localStorage.removeItem('jwt_token');
        window.location.href = '/login';
        return;
    }

    // Логика кнопки "Выйти"
    if (logoutBtn) {
        logoutBtn.addEventListener('click', () => {
            localStorage.removeItem('jwt_token'); // Удаляем токен
            window.location.href = '/login';      // Перекидываем на вход
        });
    }
});