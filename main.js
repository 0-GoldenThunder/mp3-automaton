const { app, BrowserWindow, ipcMain, dialog } = require('electron');
const fs = require('fs');
const path = require('path');
const ffmpeg = require('fluent-ffmpeg'); // Install via npm

let mainWindow;

app.on('ready', () => {
    mainWindow = new BrowserWindow({
        webPreferences: { nodeIntegration: true, contextIsolation: false },
    });
    mainWindow.loadFile('index.html');
});

ipcMain.handle('select-folder', async () => {
    const result = await dialog.showOpenDialog({ properties: ['openDirectory'] });
    return result.filePaths[0] || null;
});

ipcMain.handle('list-files', async (event, folderPath) => {
    if (!fs.existsSync(folderPath)) return [];
    return fs.readdirSync(folderPath);
});

ipcMain.handle('convert-to-mp3', async (event, inputPath, outputPath) => {
    return new Promise((resolve, reject) => {
        ffmpeg(inputPath).toFormat('mp3').on('end', resolve).on('error', reject).save(outputPath);
    });
});
