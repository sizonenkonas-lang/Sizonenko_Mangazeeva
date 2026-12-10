function fetchWithAuth(url, options = {}) {
    const token = localStorage.getItem('jwt_token');
    const headers = {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
        ...options.headers
    };
    return fetch(url, { ...options, headers });
}

async function fetchTasks() {
    try {
        const response = await fetchWithAuth('/api/tasks?per_page=100');
        if (response.status === 401) {
            window.location.href = '/login'; // Если токен протух
            return;
        }
        const data = await response.json();
        paintBoard(data.items);
    } catch (error) {
        console.error(error);
    }
}

// В обработчике drop:
const response = await fetchWithAuth(`/api/tasks/${taskId}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ status: newStatus })
});