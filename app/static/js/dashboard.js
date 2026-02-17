// Dashboard JavaScript - API calls for post actions

function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 3000);
}

async function apiCall(url, method = 'POST', body = null) {
    const options = {
        method,
        headers: { 'Content-Type': 'application/json' },
    };
    if (body) options.body = JSON.stringify(body);

    const resp = await fetch(url, options);
    const data = await resp.json();
    if (!resp.ok) {
        throw new Error(data.detail || 'Request failed');
    }
    return data;
}

async function approvePost(postId) {
    try {
        await apiCall(`/api/posts/${postId}/approve`);
        showToast('Post approved!', 'success');
        setTimeout(() => location.reload(), 500);
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function rejectPost(postId) {
    const reason = prompt('Reason for rejection (optional):');
    try {
        await apiCall(`/api/posts/${postId}/reject`, 'POST', { reason });
        showToast('Post rejected.', 'info');
        setTimeout(() => location.reload(), 500);
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function approveAndSchedule(postId) {
    try {
        // First get suggested peak time
        const accountId = document.getElementById('account-id')?.value;
        const timeResp = await fetch(`/api/posts/suggest-time/${accountId}`);
        const timeData = await timeResp.json();

        await apiCall(`/api/posts/${postId}/approve-and-schedule`, 'POST', {
            scheduled_at: timeData.suggested_time,
        });
        showToast(`Post approved and scheduled for peak time!`, 'success');
        setTimeout(() => location.reload(), 500);
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function scheduleAtPeakTime(postId) {
    try {
        const accountId = document.getElementById('account-id')?.value;
        const timeResp = await fetch(`/api/posts/suggest-time/${accountId}`);
        const timeData = await timeResp.json();

        await apiCall(`/api/posts/${postId}/schedule`, 'POST', {
            scheduled_at: timeData.suggested_time,
        });
        showToast('Post scheduled at peak time!', 'success');
        setTimeout(() => location.reload(), 500);
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function scheduleAtCustomTime(postId) {
    const input = document.getElementById('custom-schedule-time');
    if (!input || !input.value) {
        showToast('Please select a date and time.', 'error');
        return;
    }
    try {
        const scheduledAt = new Date(input.value).toISOString();
        await apiCall(`/api/posts/${postId}/schedule`, 'POST', {
            scheduled_at: scheduledAt,
        });
        showToast('Post scheduled!', 'success');
        setTimeout(() => location.reload(), 500);
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function postNow(postId) {
    if (!confirm('Are you sure you want to post this to LinkedIn right now?')) return;
    try {
        await apiCall(`/api/posts/${postId}/post-now`);
        showToast('Post published to LinkedIn!', 'success');
        setTimeout(() => location.reload(), 500);
    } catch (e) {
        showToast(e.message, 'error');
    }
}

// Reject modal
function showRejectModal() {
    const modal = document.getElementById('reject-modal');
    if (modal) {
        modal.classList.remove('hidden');
        modal.classList.add('flex');
    }
}

function hideRejectModal() {
    const modal = document.getElementById('reject-modal');
    if (modal) {
        modal.classList.add('hidden');
        modal.classList.remove('flex');
    }
}

async function confirmReject(postId) {
    const reason = document.getElementById('reject-reason')?.value || null;
    try {
        await apiCall(`/api/posts/${postId}/reject`, 'POST', { reason });
        showToast('Post rejected.', 'info');
        setTimeout(() => location.reload(), 500);
    } catch (e) {
        showToast(e.message, 'error');
    }
}

// Status filter tabs
document.addEventListener('DOMContentLoaded', () => {
    const tabs = document.querySelectorAll('.status-tab');
    const cards = document.querySelectorAll('.post-card');

    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            const status = tab.dataset.status;

            // Update tab styling
            tabs.forEach(t => {
                t.classList.remove('border-blue-500', 'text-blue-600');
                t.classList.add('border-transparent', 'text-gray-500');
            });
            tab.classList.add('border-blue-500', 'text-blue-600');
            tab.classList.remove('border-transparent', 'text-gray-500');

            // Filter cards
            cards.forEach(card => {
                if (status === 'all' || card.dataset.status === status) {
                    card.style.display = '';
                } else {
                    card.style.display = 'none';
                }
            });
        });
    });
});
