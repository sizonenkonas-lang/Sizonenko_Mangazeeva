// Вспомогательная функция для запросов с JWT-токеном
function fetchWithAuth(url, options = {}) {
    const token = localStorage.getItem('jwt_token');
    const headers = {
        'Content-Type': 'application/json',
        ...options.headers
    };
    if (token) {
        headers['Authorization'] = `Bearer ${token}`;
    }
    return fetch(url, { ...options, headers });
}

// 1. Загрузка задач с сервера (Fetch)
async function fetchTasks() {
    try {
        const response = await fetchWithAuth('/api/tasks?per_page=100');

        if (response.status === 401) {
            localStorage.removeItem('jwt_token');
            window.location.href = '/login';
            return;
        }

        if (!response.ok) throw new Error('Ошибка загрузки');
        const data = await response.json();
        paintBoard(data.items);
    } catch (error) {
        console.error(error);
        alert('Не удалось загрузить задачи. Проверьте соединение с сервером.');
    }
}

// 2. Отрисовка карточек в DOM
function renderTask(task) {
    return `
        <article class="task-card" draggable="true" data-id="${task.id}" data-priority="${task.priority}">
            <div class="task-card-head">
                <span class="priority priority-${task.priority}">${task.priority}</span>
                <span class="task-deadline">${task.deadline ? task.deadline.split('T')[0] : ""}</span>
            </div>
            <h3>${task.title}</h3>
        </article>
    `;
}

function paintBoard(tasks) {
    document.querySelectorAll('.kanban-cards').forEach(zone => zone.innerHTML = "");

    const counters = { todo: 0, in_progress: 0, done: 0 };

    tasks.forEach(t => {
        const zone = document.querySelector(`[data-dropzone="${t.status}"]`);
        if (zone) {
            zone.insertAdjacentHTML('beforeend', renderTask(t));
            counters[t.status]++;
        }
    });

    Object.keys(counters).forEach(k => {
        const el = document.getElementById('count-' + k);
        if (el) el.textContent = counters[k];
    });

    attachDragHandlers();
}

// 3. Логика Drag-and-Drop
function attachDragHandlers() {
    document.querySelectorAll('.task-card').forEach(card => {
        card.addEventListener('dragstart', (e) => {
            card.classList.add('dragging');
            e.dataTransfer.setData('text/plain', card.dataset.id);
        });
        card.addEventListener('dragend', () => card.classList.remove('dragging'));
    });

    document.querySelectorAll('.kanban-cards').forEach(zone => {
        zone.addEventListener('dragover', (e) => {
            e.preventDefault();
            zone.classList.add('dragover');
        });
        zone.addEventListener('dragleave', () => zone.classList.remove('dragover'));

        zone.addEventListener('drop', async (e) => {
            e.preventDefault();
            zone.classList.remove('dragover');

            const taskId = e.dataTransfer.getData('text/plain');
            const card = document.querySelector(`.task-card[data-id="${taskId}"]`);
            const newStatus = zone.dataset.dropzone;
            const oldZone = card.parentElement;

            if (!card || zone === oldZone) return;

            zone.appendChild(card);

            try {
                const response = await fetchWithAuth(`/api/tasks/${taskId}/status`, {
                    method: 'PATCH',
                    body: JSON.stringify({ status: newStatus })
                });

                if (!response.ok) throw new Error('Сервер отклонил');
                fetchTasks();

            } catch (error) {
                console.error(error);
                alert('Ошибка! Не удалось сохранить статус. Карточка возвращена на место.');
                oldZone.appendChild(card);
            }
        });
    });
}

// 4. Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', () => {
    fetchTasks();

    // Фильтр по приоритету
    const filterSelect = document.getElementById('filter-priority');
    if (filterSelect) {
        filterSelect.addEventListener('change', (e) => {
            const val = e.target.value;
            document.querySelectorAll('.task-card').forEach(c => {
                c.style.display = (!val || c.dataset.priority === val) ? "" : "none";
            });
        });
    }

    // Логика ИИ-Ассистента
    const aiBtn = document.getElementById('ai-btn');
    if (aiBtn) {
        aiBtn.addEventListener('click', async () => {
            const modal = document.getElementById('ai-modal');
            const text  = document.getElementById('ai-text');
            const meta  = document.getElementById('ai-meta');

            if (!modal) return;

            modal.classList.add('open');
            text.textContent = 'Анализируем ваши задачи...';
            meta.textContent = '';

            try {
                const res = await fetchWithAuth('/api/ai/advice', { method: 'POST' });
                const data = await res.json();

                if (res.ok) {
                    text.textContent = data.advice || 'Нет ответа от ИИ';
                    meta.textContent = `Задач в работе: ${data.tasks_count} • источник: ${data.source}`;
                } else {
                    text.textContent = data.error || 'Ошибка при получении совета.';
                }
            } catch (e) {
                text.textContent = 'Не удалось связаться с сервером. Попробуйте позже.';
                console.error(e);
            }
        });
    }

    // Закрытие модальных окон
    document.querySelectorAll('[data-close-modal]').forEach(el => {
        el.addEventListener('click', () => {
            document.querySelectorAll('.modal').forEach(m => m.classList.remove('open'));
        });
    });

    // --- НОВОЕ: Логика создания задач ---
    const addTaskBtn = document.getElementById('add-task-btn');
    const addTaskModal = document.getElementById('add-task-modal');
    const createTaskForm = document.getElementById('create-task-form');

    // Проверяем роль из JWT токена
    const token = localStorage.getItem('jwt_token');
    if (token && addTaskBtn) {
        try {
            const payload = JSON.parse(atob(token.split('.')[1]));
            if (payload.role === 'admin' || payload.role === 'manager') {
                addTaskBtn.style.display = 'inline-block';
            }
        } catch(e) { }
    }

    // Открытие окна создания
    if (addTaskBtn) {
        addTaskBtn.addEventListener('click', () => {
            if (addTaskModal) addTaskModal.classList.add('open');
        });
    }

    // Отправка формы
    if (createTaskForm) {
        createTaskForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const fd = new FormData(createTaskForm);
            const data = Object.fromEntries(fd);

            if (!data.assignee_id) delete data.assignee_id;

            try {
                const res = await fetchWithAuth('/api/tasks', {
                    method: 'POST',
                    body: JSON.stringify(data)
                });

                if (res.ok) {
                    addTaskModal.classList.remove('open');
                    createTaskForm.reset();
                    fetchTasks(); // Обновляем доску
                } else {
                    const err = await res.json();
                    alert('Ошибка: ' + (err.error || 'Не удалось создать задачу'));
                }
            } catch (err) {
                alert('Ошибка сети при создании задачи');
            }
        });
    }
});