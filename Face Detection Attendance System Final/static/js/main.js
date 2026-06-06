$(document).ready(function() {
    $('.select2').select2({
        theme: 'bootstrap-5',
        width: '100%'
    });

    $('[data-bs-toggle="tooltip"]').tooltip();

    $('.toast').toast({ autohide: true, delay: 3000 });

    setTimeout(function() {
        $('.alert.alert-success, .alert.alert-info').alert('close');
    }, 5000);
});

function showLoading(btn) {
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span> Loading...';
    }
}

function hideLoading(btn, text) {
    if (btn) {
        btn.disabled = false;
        btn.textContent = text || 'Submit';
    }
}

function formatDate(dateStr) {
    const date = new Date(dateStr + 'T00:00:00');
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    });
}

function formatTime(timeStr) {
    if (!timeStr) return '-';
    const [h, m] = timeStr.split(':');
    const hour = parseInt(h);
    const ampm = hour >= 12 ? 'PM' : 'AM';
    const hour12 = hour % 12 || 12;
    return hour12 + ':' + m + ' ' + ampm;
}
