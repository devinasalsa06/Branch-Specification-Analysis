document.addEventListener('DOMContentLoaded', function() {
    // Update current time
    function updateTime() {
        const timeElement = document.getElementById('current-time');
        if (timeElement) {
            const now = new Date();
            timeElement.textContent = now.toLocaleString('en-US', {
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit',
                hour12: false,
                day: '2-digit',
                month: 'short',
                year: 'numeric'
            });
        }
    }
    
    // Update time every second
    setInterval(updateTime, 1000);
    updateTime();

    // Toast notification utility
    window.showToast = function(message, type = 'info') {
        const toastEl = document.getElementById('notification-toast');
        const toastMessage = document.getElementById('toast-message');
        
        if (toastEl && toastMessage) {
            toastMessage.textContent = message;
            
            // Create bootstrap toast instance
            const toast = new bootstrap.Toast(toastEl, {
                delay: 3000
            });
            
            // Add type-based styling
            toastEl.classList.remove('bg-success', 'bg-danger', 'bg-warning');
            switch(type) {
                case 'success':
                    toastEl.classList.add('bg-success', 'text-white');
                    break;
                case 'error':
                    toastEl.classList.add('bg-danger', 'text-white');
                    break;
                case 'warning':
                    toastEl.classList.add('bg-warning', 'text-dark');
                    break;
                default:
                    toastEl.classList.add('bg-info', 'text-white');
            }
            
            toast.show();
        }
    };

    // Error handler
    window.handleApiError = function(error) {
        console.error('API Error:', error);
        showToast('An error occurred while fetching data.', 'error');
    };
});