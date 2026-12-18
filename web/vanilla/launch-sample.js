#!/usr/bin/env node

// Simple server that injects environment variables into HTML files
const http = require('http');
const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

// Usage: node launch-sample.js [sample-dir] [--no-open]
//   sample-dir defaults to the current directory, so from a sample folder
//   (e.g. web/vanilla/inbox) you can run: node ../launch-sample.js
//   --no-open (or NO_OPEN=1) skips opening a browser window.
const args = process.argv.slice(2);
const NO_OPEN = args.includes('--no-open') || !!process.env.NO_OPEN;
const BASE_PORT = Number(process.env.PORT) || 8000;
const SAMPLE_DIR = fs.realpathSync(path.resolve(args.find((a) => !a.startsWith('--')) || process.cwd()));
// Loopback only: the sample folder's .env can hold your API key.
const HOST = '127.0.0.1';

if (!fs.existsSync(path.join(SAMPLE_DIR, 'index.html'))) {
  console.error(`No index.html in ${SAMPLE_DIR}. Pass a sample folder, e.g. node launch-sample.js inbox`);
  process.exit(1);
}

// Read .env file if it exists
function loadEnv() {
  const envFile = path.join(SAMPLE_DIR, '.env');
  const env = {};
  
  if (fs.existsSync(envFile)) {
    const content = fs.readFileSync(envFile, 'utf8');
    content.split('\n').forEach(line => {
      const match = line.match(/^([^=]+)=(.*)$/);
      if (match) {
        const key = match[1].trim();
        const value = match[2].trim().replace(/^["']|["']$/g, '');
        env[key] = value;
      }
    });
  }
  
  return env;
}

const env = loadEnv();
// Check both COURIER_ and VITE_COURIER_ prefixed versions
const userId = env.COURIER_USER_ID || env.VITE_COURIER_USER_ID || '';
const jwt = env.COURIER_JWT || env.VITE_COURIER_JWT || '';

// A JSON string that is also safe inside a <script> tag.
function scriptString(value) {
  return JSON.stringify(value).replace(/</g, '\\u003c');
}

function isInside(filePath) {
  return filePath === SAMPLE_DIR || filePath.startsWith(SAMPLE_DIR + path.sep);
}

const server = http.createServer((req, res) => {
  // Only answer requests addressed to this machine (blocks DNS rebinding).
  const hostname = (req.headers.host || '').replace(/:\d+$/, '');
  if (!['localhost', '127.0.0.1'].includes(hostname)) {
    res.writeHead(403);
    res.end('Forbidden');
    return;
  }

  let urlPath;
  try {
    urlPath = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
  } catch {
    res.writeHead(400);
    res.end('Bad Request');
    return;
  }

  // Never serve dotfiles such as .env.
  if (urlPath.split(/[\\/]/).some((part) => part.startsWith('.'))) {
    res.writeHead(403);
    res.end('Forbidden');
    return;
  }

  let filePath = path.join(SAMPLE_DIR, urlPath === '/' ? 'index.html' : urlPath);

  // Stay inside the sample folder, after following symlinks.
  if (!isInside(filePath) || (fs.existsSync(filePath) && !isInside(fs.realpathSync(filePath)))) {
    res.writeHead(403);
    res.end('Forbidden');
    return;
  }

  // Default to index.html if file doesn't exist
  if (!fs.existsSync(filePath) || !fs.statSync(filePath).isFile()) {
    filePath = path.join(SAMPLE_DIR, 'index.html');
  }
  
  fs.readFile(filePath, 'utf8', (err, content) => {
    if (err) {
      res.writeHead(404);
      res.end('Not Found');
      return;
    }
    
    // If it's an HTML file, inject the environment variables
    if (path.extname(filePath) === '.html') {
      // Inject script tag before closing </body> tag
      const injectionScript = `
    <script>
      window.COURIER_USER_ID = ${scriptString(userId)};
      window.COURIER_JWT = ${scriptString(jwt)};
    </script>
`;
      content = content.replace('</body>', () => injectionScript + '</body>');
    }
    
    // Set appropriate content type
    const ext = path.extname(filePath);
    const contentTypes = {
      '.html': 'text/html',
      '.js': 'application/javascript',
      '.css': 'text/css',
      '.svg': 'image/svg+xml',
    };
    
    res.writeHead(200, { 'Content-Type': contentTypes[ext] || 'text/plain' });
    res.end(content);
  });
});

function findAvailablePort(startPort, callback) {
  const server = http.createServer();
  
  server.listen(startPort, HOST, () => {
    const port = server.address().port;
    server.close(() => {
      callback(null, port);
    });
  });
  
  server.on('error', (err) => {
    if (err.code === 'EADDRINUSE') {
      findAvailablePort(startPort + 1, callback);
    } else {
      callback(err, null);
    }
  });
}

findAvailablePort(BASE_PORT, (err, port) => {
  if (err) {
    console.error('Failed to find available port:', err);
    process.exit(1);
  }
  
  server.on('error', (err) => {
    if (err.code === 'EADDRINUSE') {
      console.error(`Port ${port} is already in use. This shouldn't happen.`);
    } else {
      console.error('Server error:', err);
    }
    process.exit(1);
  });
  
  server.listen(port, HOST, () => {
    console.log(`\n🚀 Server running at http://localhost:${port}`);
    console.log(`📁 Serving: ${SAMPLE_DIR}`);
    if (userId && jwt) {
      console.log(`✅ Environment variables loaded`);
    } else {
      console.log(`⚠️  No environment variables found. Set COURIER_USER_ID and COURIER_JWT in .env file`);
    }
    console.log(`\nPress Ctrl+C to stop\n`);
    
    if (NO_OPEN) return;
    try {
      const platform = process.platform;
      if (platform === 'darwin') {
        execSync(`open http://localhost:${port}`);
      } else if (platform === 'win32') {
        execSync(`start http://localhost:${port}`);
      } else {
        execSync(`xdg-open http://localhost:${port}`);
      }
    } catch (e) {
      // Ignore errors opening browser
    }
  });
});

