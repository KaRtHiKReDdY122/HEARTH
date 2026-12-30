const state = {
  categories: [],
  dashboard: null,
  report: null,
  activeView: 'dashboard',
  month: null,
  currency: 'INR',
  transactionPage: 1,
  analyticsInitialized: false,
};

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const money = (value) => new Intl.NumberFormat(undefined, {
  style: 'currency', currency: state.currency, maximumFractionDigits: 2,
}).format(Number(value) || 0);
const escapeHTML = (value) => String(value ?? '').replace(/[&<>"']/g, (char) => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
}[char]));
const monthLabel = (month) => new Date(`${month}-01T12:00:00`).toLocaleDateString(undefined, {
  month: 'long', year: 'numeric',
});

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: { ...(options.body ? { 'Content-Type': 'application/json' } : {}), ...options.headers },
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.error || `Request failed (${response.status}).`);
  return payload;
}

function showError(message) {
  const node = $('#app-error');
  node.textContent = message;
  node.hidden = false;
}

function clearError() {
  $('#app-error').hidden = true;
}

function toast(message) {
  const node = $('#toast');
  node.textContent = message;
  node.classList.add('show');
  window.setTimeout(() => node.classList.remove('show'), 2600);
}

function formObject(form) {
  return Object.fromEntries(new FormData(form).entries());
}

function selectCategories(select, kind = null, selected = '', placeholder = 'Choose a category') {
  const entries = state.categories.filter((category) => !kind || category.kind === kind);
  select.innerHTML = `<option value="">${escapeHTML(placeholder)}</option>` + entries.map((category) =>
    `<option value="${category.id}" ${String(category.id) === String(selected) ? 'selected' : ''}>${escapeHTML(category.name)}</option>`
  ).join('');
}

function navigate(view) {
  state.activeView = view;
  $$('.view').forEach((section) => section.classList.toggle('active', section.id === `view-${view}`));
  $$('.nav-item').forEach((button) => button.classList.toggle('active', button.dataset.view === view));
  $('#page-title').textContent = ({
    dashboard: 'Overview', transactions: 'Transactions', budgets: 'Budgets',
    goals: 'Savings goals', analytics: 'Financial analytics', reports: 'Reports',
  })[view];
  if (view === 'transactions') loadTransactions();
  if (view === 'budgets') loadBudgets();
  if (view === 'goals') loadGoals();
  if (view === 'analytics') loadAnalytics();
  if (view === 'reports') loadReportMonths();
}

async function loadCategories() {
  const response = await api('/api/categories');
  state.categories = response.items;
  const transactionCategory = $('#transaction-form [name=category_id]');
  selectCategories(transactionCategory);
  selectCategories($('#transaction-filters [name=category]'), null, '', 'All categories');
  selectCategories($('#budget-form [name=category_id]'), 'Expense');
  $('#transaction-form [name=transaction_type]').addEventListener('change', (event) => {
    selectCategories(transactionCategory, event.target.value);
  });
}

function fillMonthSelect(select, months, chosen) {
  const options = [...new Set([chosen, ...months].filter(Boolean))].sort().reverse();
  select.innerHTML = options.map((month) =>
    `<option value="${escapeHTML(month)}" ${month === chosen ? 'selected' : ''}>${escapeHTML(monthLabel(month))}</option>`
  ).join('');
}

function latestCompletedMonth(months) {
  const now = new Date();
  const currentMonth = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;
  const completed = [...months].filter((month) => month < currentMonth).sort().reverse();
  return completed[0] || [...months].sort().reverse()[0] || '';
}

function setAnalyticsMonth(month) {
  const form = $('#analytics-filters');
  const start = form.elements.start_date;
  const end = form.elements.end_date;
  if (!month) {
    start.value = '';
    end.value = '';
    return;
  }
  const [year, monthNumber] = month.split('-').map(Number);
  const lastDay = new Date(year, monthNumber, 0).getDate();
  start.value = `${month}-01`;
  end.value = `${month}-${String(lastDay).padStart(2, '0')}`;
}

async function loadDashboard(month) {
  try {
    const data = await api(`/api/dashboard${month ? `?month=${encodeURIComponent(month)}` : ''}`);
    state.dashboard = data;
    state.month = data.month;
    const historyMonths = data.monthly_performance.map((row) => row.month);
    fillMonthSelect($('#dashboard-month'), historyMonths, data.month);
    fillMonthSelect($('#report-month'), historyMonths, latestCompletedMonth(historyMonths));
    $('#dashboard-caption').textContent = `Your household in ${monthLabel(data.month)}.`;
    const values = data.metrics;
    $('#kpi-income').textContent = money(values.income);
    $('#kpi-expenses').textContent = money(values.expenses);
    $('#kpi-savings').textContent = money(values.net_savings);
    $('#kpi-rate').textContent = `${values.savings_rate.toFixed(1)}% savings rate`;
    $('#kpi-count').textContent = values.transaction_count.toLocaleString();
    $('#kpi-average').textContent = `average expense ${money(values.average_expenses)}`;
    renderCategories($('#category-breakdown'), data.category_spending);
    renderBudgetPulse(data.budgets);
    renderInsight(data);
    drawMonthlyChart(data.monthly_performance);
    clearError();
  } catch (error) {
    showError(error.message);
  }
}

function renderCategories(container, categories) {
  if (!categories.length) {
    container.innerHTML = '<p class="empty-state">No expenses recorded for this month.</p>';
    return;
  }
  const max = Math.max(...categories.map((item) => Number(item.amount)), 1);
  container.innerHTML = categories.slice(0, 6).map((item) => `
    <div class="category-row">
      <span class="category-name">${escapeHTML(item.category)}</span>
      <span class="progress-track"><span style="width:${Math.max(3, item.amount / max * 100)}%"></span></span>
      <strong>${money(item.amount)}</strong>
    </div>`).join('');
}

function renderBudgetPulse(budgets) {
  const container = $('#dashboard-budgets');
  if (!budgets.length) {
    container.innerHTML = '<p class="empty-state">No budgets set for this month yet. Add one to keep a gentle eye on spending.</p>';
    return;
  }
  container.innerHTML = budgets.slice(0, 4).map((budget) => {
    const percent = Number(budget.utilization_percent);
    return `<div class="budget-line ${percent >= 100 ? 'over' : ''}">
      <div class="budget-line-head"><span>${escapeHTML(budget.category)}</span><strong>${money(budget.actual_spend)} <span class="muted">/ ${money(budget.limit_amount)}</span></strong></div>
      <div class="progress-track"><span style="width:${Math.min(percent, 100)}%"></span></div>
    </div>`;
  }).join('');
}

function renderInsight(data) {
  const insight = $('#insight-card');
  const top = data.category_spending[0];
  const exceeded = data.budget_alerts.find((budget) => Number(budget.utilization_percent) >= 100);
  if (exceeded) {
    insight.innerHTML = `<strong>A budget needs a second look.</strong><p>${escapeHTML(exceeded.category)} reached ${Number(exceeded.utilization_percent).toFixed(0)}% of its ${monthLabel(data.month)} limit.</p>`;
  } else if (top) {
    insight.innerHTML = `<strong>${escapeHTML(top.category)} leads this month.</strong><p>${money(top.amount)} in recorded spending, ${Number(top.share_percent).toFixed(0)}% of your expenses.</p>`;
  } else {
    insight.innerHTML = '<strong>A fresh page.</strong><p>Add transactions to start seeing your household patterns.</p>';
  }
}

function drawMonthlyChart(rows) {
  const canvas = $('#monthly-chart');
  const context = canvas.getContext('2d');
  const ratio = window.devicePixelRatio || 1;
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  canvas.width = width * ratio;
  canvas.height = height * ratio;
  context.scale(ratio, ratio);
  context.clearRect(0, 0, width, height);
  if (!rows.length) {
    context.fillStyle = '#97a19a';
    context.font = '12px sans-serif';
    context.fillText('Monthly totals will appear after you add transactions.', 8, 34);
    return;
  }
  const visible = rows.slice(-6);
  const max = Math.max(1, ...visible.flatMap((row) => [Number(row.income), Number(row.expenses)]));
  const base = height - 31;
  const plotHeight = height - 53;
  context.strokeStyle = '#edf0eb';
  context.fillStyle = '#89958c';
  context.font = '9px sans-serif';
  for (let index = 0; index <= 3; index += 1) {
    const y = 9 + (plotHeight / 3) * index;
    context.beginPath();
    context.moveTo(0, y);
    context.lineTo(width, y);
    context.stroke();
  }
  const slot = width / visible.length;
  const barWidth = Math.min(20, slot * .24);
  visible.forEach((row, index) => {
    const center = slot * index + slot / 2;
    const incomeHeight = Number(row.income) / max * plotHeight;
    const expenseHeight = Number(row.expenses) / max * plotHeight;
    context.fillStyle = '#5c9474';
    context.fillRect(center - barWidth - 2, base - incomeHeight, barWidth, incomeHeight);
    context.fillStyle = '#d78c75';
    context.fillRect(center + 2, base - expenseHeight, barWidth, expenseHeight);
    context.fillStyle = '#829087';
    context.textAlign = 'center';
    context.fillText(new Date(`${row.month}-01T12:00:00`).toLocaleDateString(undefined, { month: 'short' }), center, height - 9);
  });
}

async function loadTransactions() {
  const params = new URLSearchParams(new FormData($('#transaction-filters')));
  for (const [key, value] of [...params.entries()]) if (!value) params.delete(key);
  params.set('page', state.transactionPage);
  params.set('limit', '100');
  try {
    const data = await api(`/api/transactions?${params}`);
    $('#transaction-count-label').textContent = `${data.total} recorded transaction${data.total === 1 ? '' : 's'}`;
    $('#transaction-empty').hidden = data.items.length > 0;
    const pageCount = Math.max(1, Math.ceil(data.total / data.limit));
    $('#transaction-pager').hidden = pageCount <= 1;
    $('#transaction-page-label').textContent = `Page ${data.page} of ${pageCount}`;
    $('#transactions-previous').disabled = data.page <= 1;
    $('#transactions-next').disabled = data.page >= pageCount;
    $('#transaction-rows').innerHTML = data.items.map((row) => `
      <tr>
        <td>${escapeHTML(row.transaction_date)}</td>
        <td><span class="transaction-label">${escapeHTML(row.person_merchant || row.category)}</span><span class="transaction-sub">${escapeHTML(row.notes || row.transaction_type)}</span></td>
        <td>${escapeHTML(row.category)}</td><td>${escapeHTML(row.payment_method)}</td>
        <td class="amount-cell ${row.transaction_type === 'Income' ? 'income-amount' : 'expense-amount'}">${row.transaction_type === 'Income' ? '+' : '−'}${money(row.amount)}</td>
        <td><div class="table-actions"><button type="button" data-edit-transaction="${row.id}">Edit</button><button type="button" data-delete-transaction="${row.id}">Delete</button></div></td>
      </tr>`).join('');
    $$('#transaction-rows [data-edit-transaction]').forEach((button) => {
      button.addEventListener('click', () => editTransaction(data.items.find((item) => item.id === Number(button.dataset.editTransaction))));
    });
    $$('#transaction-rows [data-delete-transaction]').forEach((button) => {
      button.addEventListener('click', () => deleteRecord(`/api/transactions/${button.dataset.deleteTransaction}`, loadTransactions));
    });
  } catch (error) { showError(error.message); }
}

function editTransaction(item) {
  const form = $('#transaction-form');
  form.elements.id.value = item.id;
  form.elements.transaction_type.value = item.transaction_type;
  selectCategories(form.elements.category_id, item.transaction_type, item.category_id);
  form.elements.amount.value = item.amount;
  form.elements.transaction_date.value = item.transaction_date;
  form.elements.person_merchant.value = item.person_merchant;
  form.elements.payment_method.value = item.payment_method;
  form.elements.notes.value = item.notes;
  $('#transaction-form-title').textContent = 'Edit transaction';
  $('#cancel-transaction-edit').hidden = false;
  form.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

function resetForm(form, title, cancelButton) {
  form.reset();
  form.elements.id.value = '';
  $(title).textContent = 'Add a transaction';
  $(cancelButton).hidden = true;
  if (form.id === 'transaction-form') selectCategories(form.elements.category_id, form.elements.transaction_type.value);
}

async function submitTransaction(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const data = formObject(form);
  const id = data.id;
  delete data.id;
  try {
    await api(id ? `/api/transactions/${id}` : '/api/transactions', {
      method: id ? 'PUT' : 'POST',
      body: JSON.stringify(data),
    });
    resetForm(form, '#transaction-form-title', '#cancel-transaction-edit');
    await Promise.all([loadTransactions(), loadDashboard(state.month)]);
    toast(id ? 'Transaction updated.' : 'Transaction saved.');
  } catch (error) { showError(error.message); }
}

async function loadBudgets() {
  try {
    const { items } = await api('/api/budgets');
    const container = $('#budget-cards');
    if (!items.length) {
      container.innerHTML = '<p class="empty-state">No budgets yet. Create a monthly limit to get started.</p>';
      return;
    }
    container.innerHTML = items.map((item) => {
      const percent = Number(item.utilization_percent);
      return `<article class="budget-card">
        <div class="card-top"><div><h3>${escapeHTML(item.category)}</h3><p>${escapeHTML(monthLabel(item.budget_month))}</p></div><div class="card-actions"><button type="button" data-edit-budget="${item.id}">Edit</button><button type="button" data-delete-budget="${item.id}">Delete</button></div></div>
        <div class="card-amount">${money(item.actual_spend)} <small>of ${money(item.limit_amount)}</small></div>
        <div class="progress-track ${percent >= 100 ? 'over' : ''}"><span style="width:${Math.min(percent, 100)}%;${percent >= 100 ? 'background:#c56d5e' : ''}"></span></div>
        <div class="card-foot"><span class="${percent >= 100 ? 'utilization-alert' : ''}">${percent.toFixed(0)}% used</span><span>${Number(item.remaining) < 0 ? `${money(Math.abs(item.remaining))} over` : `${money(item.remaining)} left`}</span></div>
      </article>`;
    }).join('');
    $$('#budget-cards [data-edit-budget]').forEach((button) => button.addEventListener('click', () => editBudget(items.find((item) => item.id === Number(button.dataset.editBudget)))));
    $$('#budget-cards [data-delete-budget]').forEach((button) => button.addEventListener('click', () => deleteRecord(`/api/budgets/${button.dataset.deleteBudget}`, loadBudgets)));
  } catch (error) { showError(error.message); }
}

function editBudget(item) {
  const form = $('#budget-form');
  form.elements.id.value = item.id;
  selectCategories(form.elements.category_id, 'Expense', item.category_id);
  form.elements.budget_month.value = item.budget_month;
  form.elements.limit_amount.value = item.limit_amount;
  $('#budget-form-title').textContent = 'Edit monthly budget';
  $('#cancel-budget-edit').hidden = false;
  form.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

async function submitBudget(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const data = formObject(form);
  const id = data.id;
  delete data.id;
  try {
    await api(id ? `/api/budgets/${id}` : '/api/budgets', {
      method: id ? 'PUT' : 'POST', body: JSON.stringify(data),
    });
    resetForm(form, '#budget-form-title', '#cancel-budget-edit');
    selectCategories(form.elements.category_id, 'Expense');
    await Promise.all([loadBudgets(), loadDashboard(state.month)]);
    toast(id ? 'Budget updated.' : 'Budget saved.');
  } catch (error) { showError(error.message); }
}

async function loadGoals() {
  try {
    const { items } = await api('/api/goals');
    const container = $('#goal-cards');
    if (!items.length) {
      container.innerHTML = '<p class="empty-state">No savings goals yet. Give one of your priorities a name.</p>';
      return;
    }
    container.innerHTML = items.map((item) => `
      <article class="goal-card">
        <div class="card-top"><div><h3>${escapeHTML(item.name)}</h3><p>${item.target_date ? `Target ${escapeHTML(item.target_date)}` : 'No target date'}</p></div><div class="card-actions"><button type="button" data-edit-goal="${item.id}">Edit</button><button type="button" data-delete-goal="${item.id}">Delete</button></div></div>
        <div class="goal-percentage">${Number(item.completion_percent).toFixed(0)}%</div>
        <div class="progress-track"><span style="width:${Math.min(Number(item.completion_percent), 100)}%"></span></div>
        <div class="card-foot"><span>${money(item.current_amount)} saved of ${money(item.target_amount)}</span><span>${money(item.remaining)} to go</span></div>
        ${item.notes ? `<p class="card-detail" style="margin-top:12px">${escapeHTML(item.notes)}</p>` : ''}
      </article>`).join('');
    $$('#goal-cards [data-edit-goal]').forEach((button) => button.addEventListener('click', () => editGoal(items.find((item) => item.id === Number(button.dataset.editGoal)))));
    $$('#goal-cards [data-delete-goal]').forEach((button) => button.addEventListener('click', () => deleteRecord(`/api/goals/${button.dataset.deleteGoal}`, loadGoals)));
  } catch (error) { showError(error.message); }
}

function editGoal(item) {
  const form = $('#goal-form');
  form.elements.id.value = item.id;
  form.elements.name.value = item.name;
  form.elements.target_amount.value = item.target_amount;
  form.elements.current_amount.value = item.current_amount;
  form.elements.target_date.value = item.target_date || '';
  form.elements.notes.value = item.notes;
  $('#goal-form-title').textContent = 'Edit savings goal';
  $('#cancel-goal-edit').hidden = false;
  form.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

async function submitGoal(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const data = formObject(form);
  const id = data.id;
  delete data.id;
  try {
    await api(id ? `/api/goals/${id}` : '/api/goals', {
      method: id ? 'PUT' : 'POST', body: JSON.stringify(data),
    });
    resetForm(form, '#goal-form-title', '#cancel-goal-edit');
    await loadGoals();
    toast(id ? 'Savings goal updated.' : 'Savings goal saved.');
  } catch (error) { showError(error.message); }
}

async function deleteRecord(path, reload) {
  if (!window.confirm('Delete this record? This cannot be undone.')) return;
  try {
    await api(path, { method: 'DELETE' });
    await reload();
    if (path.startsWith('/api/transactions/')) await loadDashboard(state.month);
    toast('Record deleted.');
  } catch (error) { showError(error.message); }
}

async function loadAnalytics() {
  try {
    if (!state.analyticsInitialized) {
      const dashboard = state.dashboard || await api('/api/dashboard');
      const months = dashboard.monthly_performance.map((row) => row.month);
      const preferredMonth = latestCompletedMonth(months);
      const monthSelect = $('#analytics-month');
      monthSelect.innerHTML = [
        '<option value="">All dates</option>',
        '<option value="custom">Custom date range</option>',
        ...[...months].sort().reverse().map((month) =>
          `<option value="${escapeHTML(month)}">${escapeHTML(monthLabel(month))}</option>`),
      ].join('');
      monthSelect.value = preferredMonth;
      setAnalyticsMonth(preferredMonth);
      state.analyticsInitialized = true;
    }
    const params = new URLSearchParams(new FormData($('#analytics-filters')));
    params.delete('reporting_month');
    for (const [key, value] of [...params.entries()]) if (!value) params.delete(key);
    const data = await api(`/api/analytics?${params}`);
    const metrics = data.metrics;
    $('#analytics-kpis').innerHTML = [
      ['Income', metrics.income], ['Expenses', metrics.expenses],
      ['Net savings', metrics.net_savings], ['Savings rate', `${metrics.savings_rate.toFixed(1)}%`],
    ].map(([label, value]) => `<article class="kpi-card"><div class="kpi-heading">${label}</div><strong>${typeof value === 'number' ? money(value) : value}</strong><small>${$('#analytics-month').value ? escapeHTML(monthLabel($('#analytics-month').value)) : 'selected date range'}</small></article>`).join('');
    const categoryContainer = $('#analytics-categories');
    if (!data.categories.length) categoryContainer.innerHTML = '<p class="empty-state">No expense data for this date range.</p>';
    else categoryContainer.innerHTML = data.categories.map((row) => `
      <div class="category-row" style="margin:12px 0">
        <span class="category-name">${escapeHTML(row.category)}</span>
        <span class="progress-track"><span style="width:${row.share_percent}%"></span></span>
        <strong>${money(row.amount)}</strong>
      </div>`).join('');
    const trend = data.monthly;
    const trendRows = trend.map((row, index) => {
      const previous = trend[index - 1]?.expenses;
      return {
        ...row,
        expense_change_percent: previous
          ? (Number(row.expenses) - Number(previous)) / Number(previous) * 100
          : null,
      };
    });
    $('#analytics-monthly').innerHTML = trendRows.length ? `
      <div class="mini-table">${trendRows.map((row) => `<div class="mini-table-row"><span>${escapeHTML(monthLabel(row.month))}</span><strong>${money(row.expenses)}</strong><span class="month-change ${Number(row.expense_change_percent) > 0 ? 'negative' : ''}">${row.expense_change_percent === null ? '—' : `${Number(row.expense_change_percent) > 0 ? '+' : ''}${Number(row.expense_change_percent).toFixed(1)}%`}</span></div>`).join('')}</div>` : '<p class="empty-state">No monthly data to compare.</p>';
    $('#unusual-spending').innerHTML = data.unusual_spending.length ? `
      <div class="mini-table">${data.unusual_spending.map((row) => `<div class="mini-table-row"><span>${escapeHTML(row.category)} · ${escapeHTML(monthLabel(row.month))}</span><strong>${money(row.amount)}</strong><span>${money(row.baseline_threshold)} threshold</span></div>`).join('')}</div>` : '<p class="empty-state">No unusually high category-month totals detected in this range.</p>';
    $('#duplicate-spending').innerHTML = data.possible_duplicates.length ? `
      <div class="mini-table">${data.possible_duplicates.map((row) => `<div class="mini-table-row"><span>${escapeHTML(row.category)} · ${escapeHTML(row.transaction_date)}</span><strong>${money(row.amount)}</strong><span>${row.duplicate_count} matching rows</span></div>`).join('')}</div>` : '<p class="empty-state">No exact duplicate candidates detected in this date range.</p>';
  } catch (error) { showError(error.message); }
}

async function loadReportMonths() {
  try {
    const dashboard = state.dashboard || await api('/api/dashboard');
    fillMonthSelect($('#report-month'), dashboard.monthly_performance.map((row) => row.month), latestCompletedMonth(dashboard.monthly_performance.map((row) => row.month)));
    await loadReport();
  } catch (error) { showError(error.message); }
}

async function loadReport() {
  const month = $('#report-month').value || state.month;
  if (!month) return;
  try {
    state.report = await api(`/api/reports/monthly?month=${encodeURIComponent(month)}`);
    const data = state.report;
    const kpis = [
      ['Income', data.metrics.income], ['Expenses', data.metrics.expenses],
      ['Net savings', data.metrics.net_savings], ['Savings rate', `${data.metrics.savings_rate.toFixed(1)}%`],
    ];
    $('#report-content').innerHTML = `
      <h3 style="margin-top:18px">${escapeHTML(monthLabel(data.month))} · household report</h3>
      <div class="report-summary">${kpis.map(([label, value]) => `<div><span>${label}</span><strong>${typeof value === 'number' ? money(value) : value}</strong></div>`).join('')}</div>
      <h3>Category breakdown</h3>
      <div class="mini-table">${data.categories.length ? data.categories.map((item) => `<div class="mini-table-row"><span>${escapeHTML(item.category)}</span><strong>${money(item.amount)}</strong><span>${Number(item.share_percent).toFixed(1)}%</span></div>`).join('') : '<p class="empty-state">No expenses in this month.</p>'}</div>
      <p class="card-detail" style="margin-top:14px">${data.transactions.length} transactions · demonstration records are fictional.</p>`;
  } catch (error) { showError(error.message); }
}

function downloadReport() {
  if (!state.report) return;
  const rows = [
    ['Date', 'Type', 'Amount', 'Category', 'Person or merchant', 'Payment method', 'Notes'],
    ...state.report.transactions.map((row) => [
      row.transaction_date, row.transaction_type, row.amount, row.category,
      row.person_merchant, row.payment_method, row.notes,
    ]),
  ];
  const csv = rows.map((row) => row.map((value) => `"${String(value ?? '').replaceAll('"', '""')}"`).join(',')).join('\r\n');
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
  link.download = `hearth-${state.report.month}-transactions.csv`;
  link.click();
  URL.revokeObjectURL(link.href);
}

function connectEvents() {
  $$('.nav-item').forEach((button) => button.addEventListener('click', () => navigate(button.dataset.view)));
  $$('[data-go]').forEach((button) => button.addEventListener('click', () => navigate(button.dataset.go)));
  $('#quick-add').addEventListener('click', () => {
    resetForm($('#transaction-form'), '#transaction-form-title', '#cancel-transaction-edit');
    navigate('transactions');
    $('#transaction-form').scrollIntoView({ behavior: 'smooth' });
  });
  $('#new-transaction').addEventListener('click', () => { resetForm($('#transaction-form'), '#transaction-form-title', '#cancel-transaction-edit'); });
  $('#transaction-form').addEventListener('submit', submitTransaction);
  $('#cancel-transaction-edit').addEventListener('click', () => resetForm($('#transaction-form'), '#transaction-form-title', '#cancel-transaction-edit'));
  $('#transaction-filters').addEventListener('submit', (event) => { event.preventDefault(); state.transactionPage = 1; loadTransactions(); });
  $('#transaction-filters').addEventListener('reset', () => {
    state.transactionPage = 1;
    window.setTimeout(loadTransactions, 0);
  });
  $('#transactions-previous').addEventListener('click', () => {
    state.transactionPage = Math.max(1, state.transactionPage - 1);
    loadTransactions();
  });
  $('#transactions-next').addEventListener('click', () => {
    state.transactionPage += 1;
    loadTransactions();
  });
  $('#budget-form').addEventListener('submit', submitBudget);
  $('#cancel-budget-edit').addEventListener('click', () => {
    resetForm($('#budget-form'), '#budget-form-title', '#cancel-budget-edit');
    selectCategories($('#budget-form [name=category_id]'), 'Expense');
  });
  $('#goal-form').addEventListener('submit', submitGoal);
  $('#cancel-goal-edit').addEventListener('click', () => resetForm($('#goal-form'), '#goal-form-title', '#cancel-goal-edit'));
  $('#dashboard-month').addEventListener('change', (event) => loadDashboard(event.target.value));
  $('#analytics-month').addEventListener('change', (event) => {
    if (event.target.value !== 'custom') setAnalyticsMonth(event.target.value);
    loadAnalytics();
  });
  $$('#analytics-filters [name=start_date], #analytics-filters [name=end_date]').forEach((input) => {
    input.addEventListener('change', () => {
      $('#analytics-month').value = 'custom';
      loadAnalytics();
    });
  });
  $('#analytics-filters').addEventListener('submit', (event) => { event.preventDefault(); loadAnalytics(); });
  $('#analytics-filters').addEventListener('reset', () => {
    $('#analytics-month').value = '';
    window.setTimeout(loadAnalytics, 0);
  });
  $('#report-form').addEventListener('submit', (event) => { event.preventDefault(); loadReport(); });
  $('#report-month').addEventListener('change', loadReport);
  $('#download-report').addEventListener('click', downloadReport);
  window.addEventListener('resize', () => state.dashboard && drawMonthlyChart(state.dashboard.monthly_performance));
}

async function init() {
  connectEvents();
  try {
    const health = await api('/api/health');
    state.currency = health.currency || 'USD';
    $('#connection-label').textContent = 'Database connected';
    $('.connection').classList.add('online');
    await loadCategories();
    await loadDashboard();
  } catch (error) {
    $('#connection-label').textContent = 'Database unavailable';
    $('.connection').classList.add('offline');
    showError(error.message);
  }
}

init();
