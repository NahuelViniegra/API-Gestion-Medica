const API_URL = '';
const PAGE_SIZE = 12;
let currentEntity = 'doctors';
let specialtiesCache = [];
let doctorsCache = [];
let patientsCache = [];
let currentData = [];
let editingId = null;
let currentSkip = 0;
let hasMore = false;

// --- Auth State ---
let authToken = localStorage.getItem('auth_token');
let currentUser = null; // { email, is_admin }

function parseJwt(token) {
    try {
        const base64Url = token.split('.')[1];
        const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
        return JSON.parse(atob(base64));
    } catch (e) {
        return null;
    }
}

function authHeaders() {
    return authToken ? { 'Authorization': `Bearer ${authToken}` } : {};
}

async function authFetch(url, options = {}) {
    options.headers = { ...options.headers, ...authHeaders() };
    const res = await fetch(url, options);
    if (res.status === 401) {
        logout();
        throw new Error('Session expired');
    }
    return res;
}

// --- DOM Elements ---
const loginScreen = document.getElementById('login-screen');
const dashboard = document.getElementById('dashboard');
const loginForm = document.getElementById('login-form');
const registerForm = document.getElementById('register-form');
const loginError = document.getElementById('login-error');
const registerError = document.getElementById('register-error');
const showRegisterLink = document.getElementById('show-register');
const showLoginLink = document.getElementById('show-login');
const loginTab = document.getElementById('login-tab');
const registerTab = document.getElementById('register-tab');

const grid = document.getElementById('main-grid');
const loader = document.getElementById('loader');
const pageTitle = document.getElementById('page-title');
const pageSubtitle = document.getElementById('page-subtitle');
const navMenu = document.getElementById('nav-menu');
const navPatients = document.getElementById('nav-patients');
const fabAdd = document.getElementById('fab-add');
const modal = document.getElementById('modal');
const closeModalBtn = document.getElementById('close-modal');
const formFields = document.getElementById('form-fields');
const dynamicForm = document.getElementById('dynamic-form');
const modalTitle = document.getElementById('modal-title');
const loadMoreContainer = document.getElementById('load-more-container');
const btnLoadMore = document.getElementById('btn-load-more');
const btnLogout = document.getElementById('btn-logout');
const userInfoEl = document.getElementById('user-info');

// --- Auth UI ---
showRegisterLink.addEventListener('click', e => {
    e.preventDefault();
    loginTab.classList.add('hidden');
    registerTab.classList.remove('hidden');
    loginError.classList.add('hidden');
});
showLoginLink.addEventListener('click', e => {
    e.preventDefault();
    registerTab.classList.add('hidden');
    loginTab.classList.remove('hidden');
    registerError.classList.add('hidden');
});

loginForm.addEventListener('submit', async e => {
    e.preventDefault();
    loginError.classList.add('hidden');
    const body = new URLSearchParams({
        username: document.getElementById('login-email').value,
        password: document.getElementById('login-password').value,
    });
    try {
        const res = await fetch(`${API_URL}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: body,
        });
        if (!res.ok) {
            const err = await res.json();
            loginError.textContent = err.detail || 'Error al iniciar sesión';
            loginError.classList.remove('hidden');
            return;
        }
        const data = await res.json();
        authToken = data.access_token;
        localStorage.setItem('auth_token', authToken);
        showDashboard();
    } catch (e) {
        loginError.textContent = 'Error de conexión';
        loginError.classList.remove('hidden');
    }
});

registerForm.addEventListener('submit', async e => {
    e.preventDefault();
    registerError.classList.add('hidden');
    const payload = {
        first_name: document.getElementById('reg-first').value,
        last_name: document.getElementById('reg-last').value,
        email: document.getElementById('reg-email').value,
        password: document.getElementById('reg-password').value,
    };
    try {
        const res = await fetch(`${API_URL}/auth/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
        });
        if (!res.ok) {
            const err = await res.json();
            registerError.textContent = err.detail || 'Error al registrarse';
            registerError.classList.remove('hidden');
            return;
        }
        // Auto-login after registration
        const loginBody = new URLSearchParams({
            username: payload.email,
            password: payload.password,
        });
        const loginRes = await fetch(`${API_URL}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: loginBody,
        });
        if (loginRes.ok) {
            const data = await loginRes.json();
            authToken = data.access_token;
            localStorage.setItem('auth_token', authToken);
            showDashboard();
        }
    } catch (e) {
        registerError.textContent = 'Error de conexión';
        registerError.classList.remove('hidden');
    }
});

function logout() {
    authToken = null;
    currentUser = null;
    localStorage.removeItem('auth_token');
    dashboard.classList.add('hidden');
    loginScreen.classList.remove('hidden');
    loginForm.reset();
    registerForm.reset();
    loginTab.classList.remove('hidden');
    registerTab.classList.add('hidden');
}

function showDashboard() {
    currentUser = parseJwt(authToken);
    if (!currentUser) { logout(); return; }

    // Check token expiration
    if (currentUser.exp && currentUser.exp * 1000 < Date.now()) {
        logout();
        return;
    }

    loginScreen.classList.add('hidden');
    dashboard.classList.remove('hidden');

    // User info in sidebar
    userInfoEl.innerHTML = '';
    const strong = document.createElement('strong');
    strong.textContent = currentUser.sub;
    userInfoEl.appendChild(strong);
    const badge = document.createElement('span');
    badge.className = 'user-badge';
    badge.textContent = currentUser.is_admin ? 'Admin' : 'Paciente';
    userInfoEl.appendChild(badge);

    // Hide "Pacientes" nav for non-admin users
    if (!currentUser.is_admin) {
        navPatients.classList.add('hidden');
    } else {
        navPatients.classList.remove('hidden');
    }

    // Reset to doctors view
    currentEntity = 'doctors';
    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    const doctorsNav = navMenu.querySelector('[data-target="doctors"]');
    if (doctorsNav) doctorsNav.classList.add('active');
    pageTitle.innerText = entityMap[currentEntity].title;
    pageSubtitle.innerText = entityMap[currentEntity].subtitle;

    updateAddButtonVisibility();
    fetchAndRender(currentEntity);
}

function updateAddButtonVisibility() {
    // Show "Agregar" button based on role and entity
    if (currentUser && currentUser.is_admin) {
        fabAdd.classList.remove('hidden');
    } else if (currentEntity === 'appointments') {
        fabAdd.classList.remove('hidden'); // Patients can create their own appointments
    } else {
        fabAdd.classList.add('hidden');
    }
}

btnLogout.addEventListener('click', logout);

// --- Safe DOM helper ---
function el(tag, attrs = {}, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
        if (k === 'className') node.className = v;
        else if (k === 'textContent') node.textContent = v;
        else node.setAttribute(k, v);
    }
    children.forEach(child => node.appendChild(
        typeof child === 'string' ? document.createTextNode(child) : child
    ));
    return node;
}

function buildSelectOptions(items, valueKey, labelFn) {
    const defaultOpt = el('option', { value: '' }, 'Seleccione...');
    defaultOpt.disabled = true;
    defaultOpt.selected = true;
    return [defaultOpt, ...items.map(i => {
        const opt = document.createElement('option');
        opt.value = i[valueKey];
        opt.textContent = labelFn(i);
        return opt;
    })];
}

// --- Entity Configurations ---
const entityMap = {
    'doctors': {
        title: 'Médicos', subtitle: 'Listado de profesionales', apiPath: '/doctors/',
        cardBuilder: (item) => {
            const badge = el('div', { className: 'badge' }, item.specialty ? item.specialty.name : 'General');
            return el('div', {},
                el('h3', { textContent: `Dr/a. ${item.first_name} ${item.last_name}` }),
                badge,
                el('p', {}, el('strong', { textContent: 'Matrícula: ' }), String(item.registration_num)),
                buildActions(item.id)
            );
        },
        formFields: () => `
            <div class="form-group"><label>Nombre</label><input type="text" id="f_firstName" class="form-control" required></div>
            <div class="form-group"><label>Apellido</label><input type="text" id="f_lastName" class="form-control" required></div>
            <div class="form-group"><label>Nº Matrícula</label><input type="number" id="f_regNum" class="form-control" required></div>
            <div class="form-group"><label>Especialidad</label><select id="f_specId" class="form-control" required></select></div>
        `,
        afterFormRender: () => {
            const select = document.getElementById('f_specId');
            buildSelectOptions(specialtiesCache, 'id', s => s.name).forEach(o => select.appendChild(o));
        },
        getData: () => ({
            first_name: document.getElementById('f_firstName').value,
            last_name: document.getElementById('f_lastName').value,
            registration_num: parseInt(document.getElementById('f_regNum').value),
            specialty_id: parseInt(document.getElementById('f_specId').value)
        }),
        fillData: (item) => {
            document.getElementById('f_firstName').value = item.first_name;
            document.getElementById('f_lastName').value = item.last_name;
            document.getElementById('f_regNum').value = item.registration_num;
            document.getElementById('f_specId').value = item.specialty_id;
        }
    },
    'specialties': {
        title: 'Especialidades', subtitle: 'Especialidades clínicas disponibles', apiPath: '/specialties/',
        cardBuilder: (item) => el('div', {},
            el('h3', { textContent: item.name }),
            el('p', {}, el('strong', { textContent: 'ID: ' }), String(item.id)),
            buildActions(item.id)
        ),
        formFields: () => `<div class="form-group"><label>Nombre Especialidad</label><input type="text" id="f_name" class="form-control" required></div>`,
        getData: () => ({ name: document.getElementById('f_name').value }),
        fillData: (item) => { document.getElementById('f_name').value = item.name; }
    },
    'patients': {
        title: 'Pacientes', subtitle: 'Base de usuarios del sistema', apiPath: '/users/',
        cardBuilder: (item) => {
            const badge = el('div', { className: `badge${item.is_admin ? '' : ' user'}` }, item.is_admin ? 'Admin' : 'Paciente');
            return el('div', {},
                el('h3', { textContent: `${item.first_name} ${item.last_name}` }),
                badge,
                el('p', {}, el('strong', { textContent: 'Email: ' }), item.email),
                buildActions(item.id)
            );
        },
        formFields: () => `
            <div class="form-group"><label>Nombre</label><input type="text" id="f_firstName" class="form-control" required></div>
            <div class="form-group"><label>Apellido</label><input type="text" id="f_lastName" class="form-control" required></div>
            <div class="form-group"><label>Email</label><input type="email" id="f_email" class="form-control" required></div>
            <div class="form-group"><label>¿Es Admin?</label><select id="f_isAdmin" class="form-control" required><option value="false">No</option><option value="true">Sí</option></select></div>
        `,
        getData: () => ({
            first_name: document.getElementById('f_firstName').value,
            last_name: document.getElementById('f_lastName').value,
            email: document.getElementById('f_email').value,
            is_admin: document.getElementById('f_isAdmin').value === 'true'
        }),
        fillData: (item) => {
            document.getElementById('f_firstName').value = item.first_name;
            document.getElementById('f_lastName').value = item.last_name;
            document.getElementById('f_email').value = item.email;
            document.getElementById('f_isAdmin').value = item.is_admin ? 'true' : 'false';
        }
    },
    'appointments': {
        title: 'Turnos', subtitle: 'Agenda clínica', apiPath: '/appointments/',
        cardBuilder: (item) => {
            const doctorName = item.doctor ? `Dr. ${item.doctor.last_name}` : 'N/A';
            const patientName = item.patient ? `${item.patient.first_name} ${item.patient.last_name}` : 'N/A';
            return el('div', {},
                el('h3', { textContent: `Turno ${doctorName}` }),
                el('div', { className: 'badge' }, item.appointment_date),
                el('p', {}, el('strong', { textContent: 'Hora: ' }), item.appointment_time),
                el('p', {}, el('strong', { textContent: 'Paciente: ' }), patientName),
                buildActions(item.id)
            );
        },
        formFields: () => `
            <div class="form-group"><label>Fecha</label><input type="date" id="f_date" class="form-control" required></div>
            <div class="form-group"><label>Hora</label><input type="time" id="f_time" class="form-control" required></div>
            <div class="form-group" id="fg_patId"><label>Paciente</label><select id="f_patId" class="form-control" required></select></div>
            <div class="form-group"><label>Médico</label><select id="f_docId" class="form-control" required></div>
        `,
        afterFormRender: () => {
            const patSel = document.getElementById('f_patId');
            const docSel = document.getElementById('f_docId');

            // If patient (not admin), hide patient select and force their own ID
            if (currentUser && !currentUser.is_admin) {
                document.getElementById('fg_patId').classList.add('hidden');
                patSel.removeAttribute('required');
            } else {
                buildSelectOptions(patientsCache, 'id', p => `${p.first_name} ${p.last_name}`).forEach(o => patSel.appendChild(o));
            }
            buildSelectOptions(doctorsCache, 'id', d => `${d.last_name}${d.specialty ? ' (' + d.specialty.name + ')' : ''}`).forEach(o => docSel.appendChild(o));
        },
        getData: () => {
            const data = {
                appointment_date: document.getElementById('f_date').value,
                appointment_time: document.getElementById('f_time').value + (document.getElementById('f_time').value.length === 5 ? ':00' : ''),
                doctor_id: parseInt(document.getElementById('f_docId').value),
            };
            if (currentUser && !currentUser.is_admin) {
                // Patient self-service: use their own user ID
                data.patient_id = currentUser.user_id || parseInt(document.getElementById('f_patId').value);
            } else {
                data.patient_id = parseInt(document.getElementById('f_patId').value);
            }
            return data;
        },
        fillData: (item) => {
            document.getElementById('f_date').value = item.appointment_date;
            document.getElementById('f_time').value = item.appointment_time.slice(0, 5);
            const patSel = document.getElementById('f_patId');
            if (patSel) patSel.value = item.patient_id;
            document.getElementById('f_docId').value = item.doctor_id;
        }
    }
};

// --- Action Buttons ---
function buildActions(id) {
    const isAdmin = currentUser && currentUser.is_admin;
    const isOwnAppointment = currentEntity === 'appointments' && currentData.find(i => i.id === id)?.patient_id === (currentUser?.user_id);

    // For non-admin: only show actions for their own appointments
    if (!isAdmin && currentEntity !== 'appointments') {
        return el('div'); // empty
    }
    if (!isAdmin && currentEntity === 'appointments' && !isOwnAppointment) {
        return el('div'); // empty
    }

    const actions = el('div', { className: 'card-actions' });
    // Edit button (admin can edit anything, patient can edit own appointments)
    if (isAdmin || (currentEntity === 'appointments' && isOwnAppointment)) {
        const editBtn = el('button', { className: 'btn-action edit' }, '✏️ Editar');
        editBtn.onclick = () => editEntity(id);
        actions.appendChild(editBtn);
    }
    // Delete button (admin only)
    if (isAdmin) {
        const delBtn = el('button', { className: 'btn-action delete' }, '🗑️ Eliminar');
        delBtn.onclick = () => deleteEntity(id);
        actions.appendChild(delBtn);
    }
    return actions;
}

// --- Data Functions ---
async function fetchAndRender(entity, append = false) {
    if (!append) {
        grid.innerHTML = '';
        currentSkip = 0;
        currentData = [];
    }
    loader.classList.remove('hidden');
    loadMoreContainer.classList.add('hidden');
    
    // Warm up caches if needed for forms
    if (entity === 'doctors') await loadCache('/specialties/', d => specialtiesCache = d);
    if (entity === 'appointments') {
        if (currentUser && currentUser.is_admin) {
            await loadCache('/users/', d => patientsCache = d);
        }
        await loadCache('/doctors/', d => doctorsCache = d);
    }

    try {
        const res = await authFetch(`${API_URL}${entityMap[entity].apiPath}?skip=${currentSkip}&limit=${PAGE_SIZE}`);
        const data = await res.json();
        
        loader.classList.add('hidden');
        
        if (!Array.isArray(data)) throw new Error('Invalid Data');
        
        currentData = [...currentData, ...data];
        hasMore = data.length === PAGE_SIZE;
        currentSkip += data.length;
        
        if (data.length === 0 && currentSkip === 0) {
            grid.innerHTML = '<p style="color:var(--text-light); grid-column: 1/-1;">No hay registros aún.</p>';
            return;
        }

        data.forEach((item, index) => {
            const card = document.createElement('div');
            card.className = 'card';
            card.style.animationDelay = `${index * 0.05}s`;
            const content = entityMap[entity].cardBuilder(item);
            while (content.firstChild) card.appendChild(content.firstChild);
            grid.appendChild(card);
        });

        if (hasMore) {
            loadMoreContainer.classList.remove('hidden');
        }

    } catch (err) {
        loader.classList.add('hidden');
        if (err.message !== 'Session expired') {
            grid.innerHTML = `<p style="color:red">Error al cargar datos.</p>`;
        }
    }
}

async function loadCache(path, setter) {
    try { const r = await authFetch(API_URL + path); setter(await r.json()); } catch(e){}
}

function openModal() {
    editingId = null;
    modalTitle.innerText = `Agregar ${entityMap[currentEntity].title.slice(0, -1)}`;
    formFields.innerHTML = entityMap[currentEntity].formFields();
    if (entityMap[currentEntity].afterFormRender) entityMap[currentEntity].afterFormRender();
    modal.classList.remove('hidden');
}

function closeModal() {
    modal.classList.add('hidden');
    dynamicForm.reset();
    editingId = null;
}

async function deleteEntity(id) {
    if(!confirm('¿Estás seguro de que deseas eliminar este registro?')) return;
    try {
        const res = await authFetch(`${API_URL}${entityMap[currentEntity].apiPath}${id}`, { method: 'DELETE' });
        if(!res.ok) {
            const err = await res.json();
            alert(`Error: ${err.detail || 'Error al eliminar'}`);
            return;
        }
        fetchAndRender(currentEntity);
    } catch(e) {
        alert('Error al eliminar');
    }
}

async function editEntity(id) {
    editingId = id;
    const item = currentData.find(i => i.id === id);
    if(!item) return;

    modalTitle.innerText = `Modificar ${entityMap[currentEntity].title.slice(0, -1)}`;
    formFields.innerHTML = entityMap[currentEntity].formFields();
    if (entityMap[currentEntity].afterFormRender) entityMap[currentEntity].afterFormRender();
    
    setTimeout(() => {
        entityMap[currentEntity].fillData(item);
    }, 0);

    modal.classList.remove('hidden');
}

// --- Event Listeners ---
navMenu.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', (e) => {
        e.preventDefault();
        navMenu.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
        item.classList.add('active');
        
        currentEntity = item.dataset.target;
        pageTitle.innerText = entityMap[currentEntity].title;
        pageSubtitle.innerText = entityMap[currentEntity].subtitle;
        
        updateAddButtonVisibility();
        fetchAndRender(currentEntity);
    });
});

fabAdd.addEventListener('click', openModal);
closeModalBtn.addEventListener('click', closeModal);
modal.addEventListener('click', e => { if (e.target === modal) closeModal(); });
btnLoadMore.addEventListener('click', () => fetchAndRender(currentEntity, true));

dynamicForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = dynamicForm.querySelector('button');
    btn.disabled = true;
    btn.innerText = 'Guardando...';

    try {
        const payload = entityMap[currentEntity].getData();
        const method = editingId ? 'PATCH' : 'POST';
        const url = `${API_URL}${entityMap[currentEntity].apiPath}${editingId ? editingId : ''}`;

        const res = await authFetch(url, {
            method: method,
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(payload)
        });
        
        if(!res.ok) {
            const err = await res.json();
            alert(`Error: ${err.detail || 'Error al guardar'}`);
        } else {
            closeModal();
            fetchAndRender(currentEntity);
        }
    } catch(e) {
        if (e.message !== 'Session expired') alert('Error de conexión');
    } finally {
        btn.disabled = false;
        btn.innerText = 'Guardar';
    }
});

// --- Init ---
if (authToken) {
    const decoded = parseJwt(authToken);
    if (decoded && decoded.exp && decoded.exp * 1000 > Date.now()) {
        showDashboard();
    } else {
        logout();
    }
} else {
    loginScreen.classList.remove('hidden');
    dashboard.classList.add('hidden');
}
