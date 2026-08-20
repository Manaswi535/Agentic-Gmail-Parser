import express from 'express';
import cors from 'cors';
import dotenv from 'dotenv';
import helmet from 'helmet';
import { google } from 'googleapis';
import fs from 'fs';
import crypto from 'crypto';
import path from 'path';

dotenv.config();

const app = express();
app.use(helmet());
app.use(express.json({ limit: '10mb' }));
app.use(cors());

// Metrics tracking for Prometheus
let metrics = {
  threads_scanned: 0,
  threads_matched: 0,
  summaries_created: 0,
  model_tokens: 0,
  api_calls_total: 0,
  errors_total: 0
};

// MCP Protocol Implementation
class MCPGmailServer {
  constructor() {
    this.gmail = null;
    this.authClient = null;
    this.tokenPath = process.env.GMAIL_TOKEN_PATH || './encrypted_token.json';
    this.encryptionKey = process.env.ENCRYPTION_KEY || crypto.randomBytes(32).toString('hex');
    this.startTime = Date.now();
  }

  // Improved AES-256-GCM encryption for token storage (FR-1 requirement)
  encryptToken(token) {
    const iv = crypto.randomBytes(16);
    const key = crypto.scryptSync(this.encryptionKey, 'salt', 32);
    const cipher = crypto.createCipherGCM('aes-256-gcm', key, iv);
    
    let encrypted = cipher.update(JSON.stringify(token), 'utf8', 'hex');
    encrypted += cipher.final('hex');
    
    const authTag = cipher.getAuthTag();
    
    return {
      iv: iv.toString('hex'),
      authTag: authTag.toString('hex'),
      encrypted: encrypted
    };
  }

  decryptToken(encryptedData) {
    try {
      const data = typeof encryptedData === 'string' ? JSON.parse(encryptedData) : encryptedData;
      const key = crypto.scryptSync(this.encryptionKey, 'salt', 32);
      const decipher = crypto.createDecipherGCM('aes-256-gcm', key, Buffer.from(data.iv, 'hex'));
      
      decipher.setAuthTag(Buffer.from(data.authTag, 'hex'));
      
      let decrypted = decipher.update(data.encrypted, 'hex', 'utf8');
      decrypted += decipher.final('utf8');
      
      return JSON.parse(decrypted);
    } catch (error) {
      // Fallback for old encryption method
      console.warn('Using legacy decryption method - consider re-encrypting tokens');
      const decipher = crypto.createDecipher('aes-256-cbc', this.encryptionKey);
      let decrypted = decipher.update(encryptedData, 'hex', 'utf8');
      decrypted += decipher.final('utf8');
      return JSON.parse(decrypted);
    }
  }

  async authenticate() {
    try {
      const credentialsPath = process.env.GMAIL_CREDENTIALS_PATH || '/app/secrets/client_secret.json';
      if (!fs.existsSync(credentialsPath)) {
        throw new Error(`Credentials file not found: ${credentialsPath}`);
      }

      const credentials = JSON.parse(fs.readFileSync(credentialsPath));
      const { client_secret, client_id, redirect_uris } = credentials.installed || credentials.web;
      
      this.authClient = new google.auth.OAuth2(client_id, client_secret, redirect_uris[0]);

      // Check for existing encrypted token
      if (fs.existsSync(this.tokenPath)) {
        const encryptedToken = fs.readFileSync(this.tokenPath, 'utf8');
        const token = this.decryptToken(encryptedToken);
        this.authClient.setCredentials(token);
        
        // Test token validity with retry logic
        try {
          await this.authClient.getAccessToken();
          console.log('✓ Using cached OAuth token');
        } catch (error) {
          if (error.message.includes('invalid_grant')) {
            console.log('Token expired, attempting refresh...');
            await this.authClient.refreshAccessToken();
            
            // Save refreshed token
            const newTokenData = this.authClient.credentials;
            const encrypted = this.encryptToken(newTokenData);
            fs.writeFileSync(this.tokenPath, JSON.stringify(encrypted));
            console.log('✓ Token refreshed and saved');
          } else {
            throw new Error('TOKEN_EXPIRED');
          }
        }
      } else {
        throw new Error('NO_TOKEN_FOUND');
      }

      this.gmail = google.gmail({ version: 'v1', auth: this.authClient });
      
      // Verify connection
      const profile = await this.gmail.users.getProfile({ userId: 'me' });
      console.log(`✓ Gmail API authenticated for: ${profile.data.emailAddress}`);
      
    } catch (error) {
      console.error('Authentication failed:', error.message);
      if (error.message === 'NO_TOKEN_FOUND' || error.message === 'TOKEN_EXPIRED') {
        console.log('\n📋 Authentication Setup Required:');
        console.log('1. Run: npm run setup-auth');
        console.log('2. Complete OAuth flow in browser');
        console.log('3. Restart the server');
      }
      throw error;
    }
  }

  // MCP v0.7 Protocol: List Tools
  async listTools() {
    return {
      tools: [
        {
          name: "gmail_list_threads",
          description: "List Gmail threads with filters (FR-2)",
          inputSchema: {
            type: "object",
            properties: {
              query: { type: "string", description: "Gmail search query" },
              maxResults: { type: "number", default: 50, maximum: 500 },
              labelIds: { type: "array", items: { type: "string" } },
              dateAfter: { type: "string", description: "Date filter YYYY/MM/DD" },
              dateBefore: { type: "string", description: "Date filter YYYY/MM/DD" }
            }
          }
        },
        {
          name: "gmail_get_thread",
          description: "Get full thread details with message parsing",
          inputSchema: {
            type: "object",
            properties: {
              threadId: { type: "string", required: true }
            },
            required: ["threadId"]
          }
        },
        {
          name: "gmail_send_message",
          description: "Send Gmail message (FR-6)",
          inputSchema: {
            type: "object",
            properties: {
              to: { type: "string", required: true },
              subject: { type: "string", required: true },
              body: { type: "string", required: true },
              cc: { type: "string" },
              bcc: { type: "string" }
            },
            required: ["to", "subject", "body"]
          }
        },
        {
          name: "gmail_batch_threads",
          description: "Process multiple threads in batch (performance optimization)",
          inputSchema: {
            type: "object",
            properties: {
              threadIds: { type: "array", items: { type: "string" }, maxItems: 50 },
              format: { type: "string", enum: ["minimal", "full"], default: "minimal" }
            },
            required: ["threadIds"]
          }
        }
      ]
    };
  }

  // MCP v0.7 Protocol: Execute Tool
  async executeTool(name, arguments_) {
    const startTime = Date.now();
    metrics.api_calls_total++;
    
    try {
      let result;
      switch (name) {
        case "gmail_list_threads":
          result = await this.listThreads(arguments_);
          metrics.threads_scanned += result.content[0]?.data?.threads?.length || 0;
          break;
        case "gmail_get_thread":
          result = await this.getThread(arguments_);
          break;
        case "gmail_send_message":
          result = await this.sendMessage(arguments_);
          break;
        case "gmail_batch_threads":
          result = await this.batchGetThreads(arguments_);
          break;
        default:
          throw new Error(`Unknown tool: ${name}`);
      }
      
      // Add performance metrics
      const duration = Date.now() - startTime;
      console.log(`✓ ${name} executed in ${duration}ms`);
      
      return result;
    } catch (error) {
      metrics.errors_total++;
      console.error(`❌ Tool execution failed: ${name}`, error.message);
      return {
        isError: true,
        content: [{
          type: "text",
          text: `Error executing ${name}: ${error.message}`
        }]
      };
    }
  }

  async listThreads({ query = '', maxResults = 50, labelIds = [], dateAfter = '', dateBefore = '' }) {
    // Build search query with date filters
    let searchQuery = query;
    if (dateAfter) searchQuery += ` after:${dateAfter}`;
    if (dateBefore) searchQuery += ` before:${dateBefore}`;
    
    const params = {
      userId: 'me',
      maxResults: Math.min(maxResults, 500), // Cap for performance
      q: searchQuery.trim()
    };
    
    if (labelIds.length > 0) {
      params.labelIds = labelIds;
    }

    const response = await this.gmail.users.threads.list(params);
    const threads = response.data.threads || [];
    
    // Get thread snippets for better context
    const threadsWithSnippets = await Promise.all(
      threads.slice(0, Math.min(threads.length, 20)).map(async (thread) => {
        try {
          const threadData = await this.gmail.users.threads.get({
            userId: 'me',
            id: thread.id,
            format: 'minimal'
          });
          return {
            id: thread.id,
            historyId: thread.historyId,
            snippet: threadData.data.snippet,
            messageCount: threadData.data.messages?.length || 0
          };
        } catch (error) {
          return { id: thread.id, error: error.message };
        }
      })
    );
    
    return {
      content: [{
        type: "text",
        text: JSON.stringify({
          threads: threadsWithSnippets,
          nextPageToken: response.data.nextPageToken,
          resultSizeEstimate: response.data.resultSizeEstimate,
          query: searchQuery
        }, null, 2)
      }]
    };
  }

  async getThread({ threadId }) {
    const response = await this.gmail.users.threads.get({
      userId: 'me',
      id: threadId,
      format: 'full'
    });

    // Extract thread data according to spec (FR-4)
    const thread = response.data;
    const messages = thread.messages.map(msg => {
      const headers = msg.payload.headers;
      return {
        id: msg.id,
        date: new Date(parseInt(msg.internalDate)).toISOString(),
        from: this.extractHeaderValue(headers, 'From'),
        to: this.extractHeaderValue(headers, 'To'),
        cc: this.extractHeaderValue(headers, 'Cc'),
        subject: this.extractHeaderValue(headers, 'Subject'),
        body: this.extractMessageBody(msg.payload),
        labelIds: msg.labelIds || [],
        snippet: msg.snippet || ''
      };
    });

    // Calculate thread metadata for FR-4 (sender list & date range)
    const senders = [...new Set(messages.map(m => m.from).filter(Boolean))];
    const dates = messages.map(m => new Date(m.date)).filter(Boolean);
    const dateRange = dates.length > 0 ? {
      start: new Date(Math.min(...dates)).toISOString(),
      end: new Date(Math.max(...dates)).toISOString()
    } : null;

    return {
      content: [{
        type: "text", 
        text: JSON.stringify({
          threadId: thread.id,
          historyId: thread.historyId,
          messages,
          snippet: thread.snippet,
          senders,
          dateRange,
          messageCount: messages.length
        }, null, 2)
      }]
    };
  }

  async batchGetThreads({ threadIds, format = 'minimal' }) {
    const batchSize = 10; // Process in smaller batches for performance
    const results = [];
    
    for (let i = 0; i < threadIds.length; i += batchSize) {
      const batch = threadIds.slice(i, i + batchSize);
      const batchPromises = batch.map(async (threadId) => {
        try {
          const response = await this.gmail.users.threads.get({
            userId: 'me',
            id: threadId,
            format
          });
          return { threadId, data: response.data, error: null };
        } catch (error) {
          return { threadId, data: null, error: error.message };
        }
      });
      
      const batchResults = await Promise.all(batchPromises);
      results.push(...batchResults);
      
      // Small delay between batches to respect rate limits
      if (i + batchSize < threadIds.length) {
        await new Promise(resolve => setTimeout(resolve, 100));
      }
    }
    
    return {
      content: [{
        type: "text",
        text: JSON.stringify({
          threads: results,
          processedCount: results.length,
          successCount: results.filter(r => !r.error).length,
          errorCount: results.filter(r => r.error).length
        }, null, 2)
      }]
    };
  }

  async sendMessage({ to, subject, body, cc = '', bcc = '' }) {
    const headers = [
      `To: ${to}`,
      `Subject: ${subject}`
    ];
    
    if (cc) headers.push(`Cc: ${cc}`);
    if (bcc) headers.push(`Bcc: ${bcc}`);
    
    const message = [
      ...headers,
      '',
      body
    ].join('\n');

    const encodedMessage = Buffer.from(message).toString('base64')
      .replace(/\+/g, '-')
      .replace(/\//g, '_')
      .replace(/=+$/, '');

    const response = await this.gmail.users.messages.send({
      userId: 'me',
      requestBody: {
        raw: encodedMessage
      }
    });

    return {
      content: [{
        type: "text",
        text: JSON.stringify({
          messageId: response.data.id,
          threadId: response.data.threadId,
          status: 'sent',
          timestamp: new Date().toISOString(),
          recipients: { to, cc, bcc }
        }, null, 2)
      }]
    };
  }

  extractHeaderValue(headers, name) {
    const header = headers.find(h => h.name.toLowerCase() === name.toLowerCase());
    return header ? header.value : '';
  }

  extractMessageBody(payload) {
    let body = '';
    
    if (payload.body && payload.body.data) {
      body = Buffer.from(payload.body.data, 'base64').toString('utf-8');
    } else if (payload.parts) {
      for (const part of payload.parts) {
        if (part.mimeType === 'text/plain' && part.body && part.body.data) {
          body += Buffer.from(part.body.data, 'base64').toString('utf-8');
        } else if (part.mimeType === 'text/html' && !body && part.body && part.body.data) {
          // Fallback to HTML if no plain text
          body = Buffer.from(part.body.data, 'base64').toString('utf-8');
        }
      }
    }
    
    return body;
  }
}

// Initialize MCP Server
const mcpServer = new MCPGmailServer();

// Middleware for request logging
app.use((req, res, next) => {
  console.log(`${new Date().toISOString()} - ${req.method} ${req.path}`);
  next();
});

// MCP Protocol Endpoints
app.get('/v1/tools/list', async (req, res) => {
  try {
    const tools = await mcpServer.listTools();
    res.json(tools);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.post('/v1/tools/call', async (req, res) => {
  try {
    const { name, arguments: args } = req.body;
    const result = await mcpServer.executeTool(name, args);
    res.json(result);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Blueprint-specific endpoints (FR-1, FR-2)
app.get('/v1/context/threads', async (req, res) => {
  try {
    const result = await mcpServer.executeTool('gmail_list_threads', {
      maxResults: parseInt(req.query.maxResults) || 50,
      query: req.query.q || '',
      labelIds: req.query.labelIds ? req.query.labelIds.split(',') : [],
      dateAfter: req.query.dateAfter || '',
      dateBefore: req.query.dateBefore || ''
    });
    res.json(result);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.get('/v1/context/messages/:threadId', async (req, res) => {
  try {
    const result = await mcpServer.executeTool('gmail_get_thread', {
      threadId: req.params.threadId
    });
    res.json(result);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

app.post('/v1/context/send', async (req, res) => {
  try {
    const result = await mcpServer.executeTool('gmail_send_message', req.body);
    res.json(result);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Legacy endpoint for backward compatibility
app.get('/v1/context/list', async (req, res) => {
  try {
    const result = await mcpServer.executeTool('gmail_list_threads', {
      maxResults: parseInt(req.query.maxResults) || 10,
      query: req.query.q || ''
    });
    res.json(result);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Health check endpoint
app.get('/', (req, res) => {
  res.json({
    service: 'Gmail MCP Server',
    version: '0.3.2',
    status: mcpServer.gmail ? 'authenticated' : 'not_authenticated',
    uptime: Math.floor((Date.now() - mcpServer.startTime) / 1000),
    timestamp: new Date().toISOString(),
    mcp_protocol: 'v0.7',
    compliance: 'Blueprint FR-1,FR-2,FR-5,FR-6'
  });
});

// Enhanced Prometheus metrics endpoint (Blueprint requirement)
app.get('/metrics', (req, res) => {
  const uptime = Math.floor((Date.now() - mcpServer.startTime) / 1000);
  
  res.type('text/plain');
  res.send(`
# HELP gmail_mcp_status Server status
# TYPE gmail_mcp_status gauge
gmail_mcp_status{status="${mcpServer.gmail ? 'up' : 'down'}"} 1

# HELP gmail_mcp_uptime_seconds Uptime in seconds  
# TYPE gmail_mcp_uptime_seconds counter
gmail_mcp_uptime_seconds ${uptime}

# HELP threads_scanned_total Total threads scanned
# TYPE threads_scanned_total counter
threads_scanned_total ${metrics.threads_scanned}

# HELP threads_matched_total Total threads matched
# TYPE threads_matched_total counter  
threads_matched_total ${metrics.threads_matched}

# HELP summaries_created_total Total summaries created
# TYPE summaries_created_total counter
summaries_created_total ${metrics.summaries_created}

# HELP model_tokens_total Total model tokens used
# TYPE model_tokens_total counter
model_tokens_total ${metrics.model_tokens}

# HELP api_calls_total Total API calls
# TYPE api_calls_total counter
api_calls_total ${metrics.api_calls_total}

# HELP errors_total Total errors
# TYPE errors_total counter
errors_total ${metrics.errors_total}
  `.trim());
});

// Error handling middleware
app.use((error, req, res, next) => {
  console.error('Unhandled error:', error);
  metrics.errors_total++;
  res.status(500).json({
    error: 'Internal server error',
    timestamp: new Date().toISOString()
  });
});

// Startup sequence
async function startServer() {
  try {
    console.log('🚀 Starting Gmail MCP Server v0.3.2...');
    console.log(`📋 Blueprint compliance: FR-1,FR-2,FR-5,FR-6`);
    
    await mcpServer.authenticate();
    
    const PORT = process.env.PORT || 8200;
    const server = app.listen(PORT, '0.0.0.0', () => {
      console.log(`✅ Server running on port ${PORT}`);
      console.log(`📡 MCP Tools: http://localhost:${PORT}/v1/tools/list`);
      console.log(`🔗 Context API: http://localhost:${PORT}/v1/context/threads`);
      console.log(`💚 Health: http://localhost:${PORT}/`);
      console.log(`📊 Metrics: http://localhost:${PORT}/metrics`);
      console.log(`🔒 Security: AES-256-GCM encryption enabled`);
    });
    
    // Graceful shutdown handling
    const shutdown = (signal) => {
      console.log(`\n📡 Received ${signal}, shutting down gracefully...`);
      server.close((err) => {
        if (err) {
          console.error('❌ Error during server shutdown:', err);
          process.exit(1);
        }
        console.log('✅ Server closed successfully');
        process.exit(0);
      });
    };
    
    process.on('SIGTERM', () => shutdown('SIGTERM'));
    process.on('SIGINT', () => shutdown('SIGINT'));
    
  } catch (error) {
    console.error('❌ Server startup failed:', error.message);
    if (error.message.includes('NO_TOKEN_FOUND')) {
      console.log('\n🔧 Run setup first:');
      console.log('   npm run setup-auth');
    }
    process.exit(1);
  }
}

startServer();
