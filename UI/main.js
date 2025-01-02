// let's just start

const { app, BrowserWindow, ipcMain } = require('electron');
const path = require('path');

function createWindow () {
  const win = new BrowserWindow({
    width: 800,
    height: 600,
    webPreferences: {
      preload: path.join(__dirname, 'script.js'), // Change this path if needed
      contextIsolation: true,
      enableRemoteModule: false,
    }
  });

  win.loadFile('git/index.html');
}

app.whenReady().then(createWindow);

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

app.on('activate', () => {
  if (BrowserWindow.getAllWindows().length === 0) {
    createWindow();
  }
});

ipcMain.on('form-submission', (event, data) => {
  console.log('Form data received:', data);
  // Handle the form data as needed
});
