const { ipcRenderer } = require('electron');
const NodeID3 = require('node-id3');

let folderConfigs = [];
let incompatibleFiles = [];

// Update Folder List in the UI
function updateFolderList() {
    const list = document.getElementById('folder-list');
    list.innerHTML = '';
    folderConfigs.forEach((folder, index) => {
        const item = document.createElement('li');
        item.innerHTML = `
            <strong>${folder.path}</strong>
            <button class="edit-metadata" data-index="${index}">Edit Metadata</button>
        `;
        list.appendChild(item);
    });

    document.querySelectorAll('.edit-metadata').forEach(button => {
        button.addEventListener('click', (e) => {
            const index = e.target.dataset.index;
            openMetadataEditor(folderConfigs[index]);
        });
    });
}

// Add Folder
document.getElementById('add-folder').addEventListener('click', async () => {
    const folderPath = await ipcRenderer.invoke('select-folder');
    if (folderPath) {
        folderConfigs.push({ path: folderPath });
        updateFolderList();
    }
});

// Check Compatibility
document.getElementById('check-compatibility').addEventListener('click', async () => {
    incompatibleFiles = [];
    for (const folder of folderConfigs) {
        const files = await ipcRenderer.invoke('list-files', folder.path);
        const audioFiles = files.filter(file => /\.(wav|flac|ogg|aac)$/i.test(file));
        audioFiles.forEach(file => {
            incompatibleFiles.push({ path: `${folder.path}/${file}`, format: file.split('.').pop().toUpperCase() });
        });
    }

    const resultsDiv = document.getElementById('compatibility-results');
    const fileList = document.getElementById('incompatible-files');
    fileList.innerHTML = '';

    incompatibleFiles.forEach(file => {
        const item = document.createElement('li');
        item.textContent = `${file.path} (Format: ${file.format})`;
        fileList.appendChild(item);
    });

    resultsDiv.style.display = incompatibleFiles.length > 0 ? 'block' : 'none';
});

// Convert Files
document.getElementById('convert-files').addEventListener('click', async () => {
    for (const file of incompatibleFiles) {
        const outputPath = file.path.replace(/\.(wav|flac|ogg|aac)$/i, '.mp3');
        await ipcRenderer.invoke('convert-to-mp3', file.path, outputPath);
    }
    alert('Conversion completed.');
});

// Open Metadata Editor
function openMetadataEditor(folder) {
    const editorSection = document.getElementById('metadata-editor');
    const fileList = document.getElementById('file-list');
    fileList.innerHTML = '';
    editorSection.style.display = 'block';

    ipcRenderer.invoke('list-files', folder.path).then(files => {
        const mp3Files = files.filter(file => file.endsWith('.mp3'));
        mp3Files.forEach(file => {
            const filePath = `${folder.path}/${file}`;
            const tags = NodeID3.read(filePath);
            const item = document.createElement('li');
            item.innerHTML = `
                <strong>${file}</strong>
                <label>Title: <input type="text" data-path="${filePath}" data-field="title" value="${tags.title || ''}"></label>
                <label>Artist: <input type="text" data-path="${filePath}" data-field="artist" value="${tags.artist || ''}"></label>
                <label>Album: <input type="text" data-path="${filePath}" data-field="album" value="${tags.album || ''}"></label>
                <label>Genre: <input type="text" data-path="${filePath}" data-field="genre" value="${tags.genre || ''}"></label>
                <button class="save-metadata" data-path="${filePath}">Save</button>
            `;
            fileList.appendChild(item);
        });

        document.querySelectorAll('.save-metadata').forEach(button => {
            button.addEventListener('click', (e) => {
                const filePath = e.target.dataset.path;
                const inputs = document.querySelectorAll(`input[data-path="${filePath}"]`);
                const newTags = {};
                inputs.forEach(input => {
                    newTags[input.dataset.field] = input.value;
                });
                NodeID3.write(newTags, filePath);
                alert(`Metadata updated for ${filePath}`);
            });
        });
    });
}
