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

// DOM Elements
const grid = document.getElementById('main-grid');
const loader = document.getElementById('loader');
const pageTitle = document.getElementById('page-title');
const pageSubtitle = document.getElementById('page-subtitle');
const navItems = document.querySelectorAll('.nav-item');
const fabAdd = document.getElementById('fab-add');
const modal = document.getElementById('modal');
const closeModalBtn = document.getElementById('close-modal');
const formFields = document.getElementById('form-fields');
const dynamicForm = document.getElementById('dynamic-form');
const modalTitle = document.getElementById('modal-title');
const loadMoreContainer = document.getElementById('load-more-container');
const btnLoadMore = document.getElementById('btn-load-more');

// Safe DOM helper — prevents XSS by never inserting raw HTML from the API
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

// Static select options (safe — values from API used in attributes, labels in textContent)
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

// Entity Configurations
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
        title: 'Turnos', subtitle: 'Agenda clínica de hoy', apiPath: '/appointments/',
        cardBuilder: (item) => {
            const doctorName = item.doctor ? `Dr. ${item.doctor.last_name}` : 'N/A';
            const patientName = item.patient ? `${item.patient.first_name} ${item.patient.last_name}` : 'N/A';
            return el('div', {},
                el('h3', { textContent: `Turno ${doctorName}` }),
                el('div', { className: 'badge' }, item.appointment_date),
                el('p', {}, el('strong', { textContent: 'Hora: ' }), item.appointment_time),
                el('p', {}, el('strong', { textContent: 'Paciente: ' }), patientName),
                buildActions(item.id, currentEntity !== 'appointments') // Hide Edit for appointments to simplify logic, or we can allow it
            );
        },
        formFields: () => `
            <div class="form-group"><label>Fecha</label><input type="date" id="f_date" class="form-control" required></div>
            <div class="form-group"><label>Hora</label><input type="time" id="f_time" class="form-control" required></div>
            <div class="form-group"><label>Paciente</label><select id="f_patId" class="form-control" required></select></div>
            <div class="form-group"><label>Médico</label><select id="f_docId" class="form-control" required></select></div>
        `,
        afterFormRender: () => {
            const patSel = document.getElementById('f_patId');
            const docSel = document.getElementById('f_docId');
            buildSelectOptions(patientsCache, 'id', p => `${p.first_name} ${p.last_name}`).forEach(o => patSel.appendChild(o));
            buildSelectOptions(doctorsCache, 'id', d => `${d.last_name}${d.specialty ? ' (' + d.specialty.name + ')' : ''}`).forEach(o => docSel.appendChild(o));
        },
        getData: () => ({
            appointment_date: document.getElementById('f_date').value,
            appointment_time: document.getElementById('f_time').value + (document.getElementById('f_time').value.length === 5 ? ':00' : ''),
            patient_id: parseInt(document.getElementById('f_patId').value),
            doctor_id: parseInt(document.getElementById('f_docId').value)
        }),
        fillData: (item) => {
            document.getElementById('f_date').value = item.appointment_date;
            document.getElementById('f_time').value = item.appointment_time.slice(0, 5);
            document.getElementById('f_patId').value = item.patient_id;
            document.getElementById('f_docId').value = item.doctor_id;
        }
    }
};

// Builder for Action Buttons
function buildActions(id) {
    const editBtn = el('button', { className: 'btn-action edit' }, '✏️ Editar');
    editBtn.onclick = () => editEntity(id);
    const delBtn = el('button', { className: 'btn-action delete' }, '🗑️ Eliminar');
    delBtn.onclick = () => deleteEntity(id);
    return el('div', { className: 'card-actions' }, editBtn, delBtn);
}

// Functions
async function fetchAndRender(entity, append = false) {
    if (!append) {
        grid.innerHTML = '';
        currentSkip = 0;
        currentData = [];
    }
    loader.classList.remove('hidden');
    loadMoreContainer.classList.add('hidden');
    
    // Warm up caches if needed for forms
    if(entity === 'doctors') await loadCache('/specialties/', d => specialtiesCache = d);
    if(entity === 'appointments') {
        await loadCache('/users/', d => patientsCache = d);
        await loadCache('/doctors/', d => doctorsCache = d);
    }

    try {
        const res = await fetch(`${API_URL}${entityMap[entity].apiPath}?skip=${currentSkip}&limit=${PAGE_SIZE}`);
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
            // cardBuilder returns a wrapper div — move its children into card
            while (content.firstChild) card.appendChild(content.firstChild);
            grid.appendChild(card);
        });

        // Show or hide the load-more button
        if (hasMore) {
            loadMoreContainer.classList.remove('hidden');
        }

    } catch (err) {
        loader.classList.add('hidden');
        grid.innerHTML = `<p style="color:red">Error al cargar datos.</p>`;
    }
}

async function loadCache(path, setter) {
    try { const r = await fetch(API_URL + path); setter(await r.json()); } catch(e){}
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
        const res = await fetch(`${API_URL}${entityMap[currentEntity].apiPath}${id}`, { method: 'DELETE' });
        if(!res.ok) throw new Error();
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
    
    // Defer fillData to ensure DOM is ready
    setTimeout(() => {
        entityMap[currentEntity].fillData(item);
    }, 0);

    modal.classList.remove('hidden');
}

// Event Listeners
navItems.forEach(item => {
    item.addEventListener('click', (e) => {
        e.preventDefault();
        navItems.forEach(n => n.classList.remove('active'));
        item.classList.add('active');
        
        currentEntity = item.dataset.target;
        pageTitle.innerText = entityMap[currentEntity].title;
        pageSubtitle.innerText = entityMap[currentEntity].subtitle;
        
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

        const res = await fetch(url, {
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
        alert('Error de conexión');
    } finally {
        btn.disabled = false;
        btn.innerText = 'Guardar';
    }
});

// Init
fetchAndRender(currentEntity);
