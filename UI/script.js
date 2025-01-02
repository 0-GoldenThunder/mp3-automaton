// Ensure Electron APIs are accessible securely
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld(
    'electron',
    {
        ipcRenderer: ipcRenderer
    }
);

// DOMContentLoaded listener to ensure the DOM is fully loaded before running the script
document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('exampleForm');
    const resultDiv = document.getElementById('result');

    form.addEventListener('submit', function(event) {
        event.preventDefault();
        
        const pathInput = document.getElementById('pathInput').value;
        const tagSelect = document.getElementById('tagSelect').value;
        
        // Display the values in the result div
        resultDiv.innerHTML = `<p>Path: ${pathInput}</p><p>Selected Tag: ${tagSelect}</p>`;

        // Send form data to the main process
        ipcRenderer.send('form-submission', { pathInput, tagSelect });
    });
});

console.log("Hello dev");
