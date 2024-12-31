const chokidar = require('chokidar');
const NodeID3 = require('node-id3');
const path = require('path');
const fs = require('fs');

// Folders to watch
const foldersToWatch = [
    'C:/path/to/first/folder',
    'C:/path/to/second/folder',
    'C:/path/to/third/folder'
];
const configPath = NaN

// Initialize watcher for each folder
const watchers = foldersToWatch.map(folderToWatch => {
    const watcher = chokidar.watch(folderToWatch, {
        persistent: true,
        ignoreInitial: true,
    });

    // Helper to find the first image file in the same folder
    function findImageFile(directory) {
        const imageExtensions = ['.jpg', '.jpeg', '.png'];
        const files = fs.readdirSync(directory);
        return files.find(file => imageExtensions.includes(path.extname(file).toLowerCase()));
    }

    // Event listener for new files
    watcher.on('add', (filePath) => {
        if (path.extname(filePath).toLowerCase() === '.mp3') {
            console.log(`New MP3 file detected: ${filePath}`);

            const fileDirectory = path.dirname(filePath);
            const imageFile = findImageFile(fileDirectory);

            if (!imageFile) {
                console.warn(`No album cover found in ${fileDirectory}`);
            }

            // Automate metadata
            const tags = {
                title: path.basename(filePath, '.mp3'), // Set title to file name without extension
                artist: 'Unknown Artist', // Default artist
                album: 'Unknown Album',  // Default album
                genre: 'Pop',           // Default genre
                year: new Date().getFullYear().toString(), // Current year
                comment: {
                    language: 'eng',
                    text: 'Automatically tagged',
                },
                image: imageFile ? {
                    mime: `image/${path.extname(imageFile).slice(1)}`, // Extract MIME type
                    type: {
                        id: 3,
                        name: 'Front cover',
                    },
                    description: 'Album Cover',
                    imageBuffer: fs.readFileSync(path.join(fileDirectory, imageFile)), // Read image as buffer
                } : undefined,
            };

            NodeID3.write(tags, filePath, (err) => {
                if (err) {
                    console.error(`Failed to update metadata for ${filePath}:`, err);
                } else {
                    console.log(`Metadata updated for ${filePath}`);
                }
            });
        }
    });

    console.log(`Watching folder: ${folderToWatch}`);
    return watchers;
});