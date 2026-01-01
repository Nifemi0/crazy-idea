document.addEventListener('DOMContentLoaded', () => {
    chrome.storage.local.get(['status', 'workerId'], (data) => {
        if (data.status) {
            document.getElementById('status').textContent = data.status;
            document.getElementById('status').style.color = data.status === "Connected" ? "#0f0" : "red";
        }
        if (data.workerId) {
            document.getElementById('workerId').textContent = data.workerId;
        }
    });
});
