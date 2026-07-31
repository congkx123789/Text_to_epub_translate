document.addEventListener('DOMContentLoaded', () => {
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const uploadStatus = document.getElementById('upload-status');
    
    const stepUpload = document.getElementById('step-upload');
    const stepMetadata = document.getElementById('step-metadata');
    const stepDownload = document.getElementById('step-download');
    
    let currentSessionId = null;

    // --- Drag and Drop Logic ---
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => dropZone.classList.add('dragover'), false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => dropZone.classList.remove('dragover'), false);
    });

    dropZone.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        handleFiles(files);
    });

    fileInput.addEventListener('change', function() {
        handleFiles(this.files);
    });

    function handleFiles(files) {
        if (files.length === 0) return;
        const file = files[0];
        
        if (!file.name.endsWith('.zip') && !file.name.endsWith('.txt')) {
            showError("Only .zip or .txt files are supported.");
            return;
        }

        uploadFile(file);
    }

    function showError(msg, el = uploadStatus) {
        el.textContent = msg;
        el.className = 'status-msg error';
        el.classList.remove('hidden');
    }

    function showStatus(msg, el = uploadStatus) {
        el.textContent = msg;
        el.className = 'status-msg';
        el.classList.remove('hidden');
    }

    function uploadFile(file) {
        showStatus("Uploading and analyzing...");
        
        const formData = new FormData();
        formData.append('file', file);

        fetch('/api/upload', {
            method: 'POST',
            body: formData
        })
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                showError("Error: " + data.error);
                return;
            }
            
            // Populate metadata step
            currentSessionId = data.session_id;
            document.getElementById('meta-title').value = data.metadata.title;
            document.getElementById('meta-author').value = data.metadata.author;
            document.getElementById('meta-desc').value = data.metadata.description;
            
            document.getElementById('stat-encoding').textContent = data.encoding;
            document.getElementById('stat-chapters').textContent = data.chapters_count;
            
            // Switch view
            stepUpload.classList.remove('active');
            stepMetadata.classList.add('active');
        })
        .catch(err => {
            showError("Network error occurred.");
            console.error(err);
        });
    }

    // --- Metadata Step Logic ---
    document.getElementById('btn-back').addEventListener('click', () => {
        stepMetadata.classList.remove('active');
        stepUpload.classList.add('active');
        currentSessionId = null;
        fileInput.value = '';
        uploadStatus.classList.add('hidden');
    });

    document.getElementById('btn-convert').addEventListener('click', () => {
        const btn = document.getElementById('btn-convert');
        const status = document.getElementById('convert-status');
        
        btn.disabled = true;
        showStatus("Generating Ebook... Please wait.", status);

        const requestData = {
            session_id: currentSessionId,
            title: document.getElementById('meta-title').value,
            author: document.getElementById('meta-author').value,
            description: document.getElementById('meta-desc').value,
            format: document.getElementById('meta-format').value
        };

        fetch('/api/convert', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(requestData)
        })
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                showError("Conversion failed: " + data.error, status);
                btn.disabled = false;
                return;
            }
            
            // Setup download link and switch view
            document.getElementById('download-link').href = data.download_url;
            
            stepMetadata.classList.remove('active');
            stepDownload.classList.add('active');
        })
        .catch(err => {
            showError("Network error during conversion.", status);
            btn.disabled = false;
            console.error(err);
        });
    });
});
