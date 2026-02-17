// Post Editor JavaScript - AI generation and form handling

const contentField = document.getElementById('post-content');
const charCount = document.getElementById('char-count');
const previewContent = document.getElementById('preview-content');

// Character counter and live preview
if (contentField) {
    contentField.addEventListener('input', () => {
        const len = contentField.value.length;
        charCount.textContent = len;
        if (len > 3000) {
            charCount.style.color = '#dc2626';
        } else {
            charCount.style.color = '';
        }
        // Update preview
        previewContent.textContent = contentField.value || 'Your post preview will appear here...';
    });
    // Initial count
    charCount.textContent = contentField.value.length;
}

async function generateWithAI() {
    const prompt = document.getElementById('ai-prompt')?.value;
    const tone = document.getElementById('ai-tone')?.value;
    const length = document.getElementById('ai-length')?.value;
    const accountId = document.getElementById('account-id')?.value;
    const btn = document.getElementById('generate-btn');
    const loading = document.getElementById('ai-loading');

    if (!prompt) {
        showToast('Please enter a topic or prompt.', 'error');
        return;
    }

    if (!accountId) {
        showToast('No LinkedIn account connected.', 'error');
        return;
    }

    btn.disabled = true;
    loading.classList.remove('hidden');

    try {
        const resp = await fetch('/api/posts/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                account_id: parseInt(accountId),
                prompt,
                tone,
                length,
            }),
        });

        const data = await resp.json();
        if (!resp.ok) throw new Error(data.detail || 'Generation failed');

        // Fill the content field with AI-generated text
        contentField.value = data.content;
        contentField.dispatchEvent(new Event('input'));

        // Update hidden post ID if we got a new draft
        const postIdField = document.getElementById('post-id');
        if (postIdField && data.id) {
            postIdField.value = data.id;
        }

        showToast('Draft generated! Review and edit before approving.', 'success');
    } catch (e) {
        showToast(e.message, 'error');
    } finally {
        btn.disabled = false;
        loading.classList.add('hidden');
    }
}

async function saveDraft() {
    const content = contentField?.value;
    const accountId = document.getElementById('account-id')?.value;
    const postId = document.getElementById('post-id')?.value;
    const visibility = document.getElementById('visibility')?.value;

    if (!content) {
        showToast('Please enter some content.', 'error');
        return;
    }

    try {
        let resp;
        if (postId) {
            // Update existing draft
            resp = await fetch(`/api/posts/${postId}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ content }),
            });
        } else {
            // Create new manual draft
            resp = await fetch('/api/posts/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    account_id: parseInt(accountId),
                    content,
                    visibility,
                }),
            });
        }

        const data = await resp.json();
        if (!resp.ok) throw new Error(data.detail || 'Save failed');

        showToast('Draft saved!', 'success');
        setTimeout(() => window.location.href = `/posts/${data.id}`, 500);
    } catch (e) {
        showToast(e.message, 'error');
    }
}

async function saveAndApprove() {
    const content = contentField?.value;
    const accountId = document.getElementById('account-id')?.value;
    const postId = document.getElementById('post-id')?.value;
    const visibility = document.getElementById('visibility')?.value;

    if (!content) {
        showToast('Please enter some content.', 'error');
        return;
    }

    try {
        let savedPost;

        if (postId) {
            // Update existing draft
            const resp = await fetch(`/api/posts/${postId}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ content }),
            });
            savedPost = await resp.json();
            if (!resp.ok) throw new Error(savedPost.detail || 'Save failed');
        } else {
            // Create new manual draft
            const resp = await fetch('/api/posts/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    account_id: parseInt(accountId),
                    content,
                    visibility,
                }),
            });
            savedPost = await resp.json();
            if (!resp.ok) throw new Error(savedPost.detail || 'Save failed');
        }

        // Now approve
        const approveResp = await fetch(`/api/posts/${savedPost.id}/approve`, { method: 'POST' });
        const approvedPost = await approveResp.json();
        if (!approveResp.ok) throw new Error(approvedPost.detail || 'Approval failed');

        showToast('Post saved and approved!', 'success');
        setTimeout(() => window.location.href = `/posts/${savedPost.id}`, 500);
    } catch (e) {
        showToast(e.message, 'error');
    }
}

// Toast function (duplicated here in case dashboard.js isn't loaded)
if (typeof showToast === 'undefined') {
    function showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.textContent = message;
        document.body.appendChild(toast);
        setTimeout(() => toast.remove(), 3000);
    }
}
