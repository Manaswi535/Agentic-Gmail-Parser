import { authenticate } from '@google-cloud/local-auth';
import fs from 'fs';
import crypto from 'crypto';
import dotenv from 'dotenv';
import path from 'path';

dotenv.config();

const SCOPES = [
  'https://www.googleapis.com/auth/gmail.readonly',
  'https://www.googleapis.com/auth/gmail.send',
  'https://www.googleapis.com/auth/gmail.modify'
];

class AuthSetup {
  constructor() {
    this.encryptionKey = process.env.ENCRYPTION_KEY || this.generateEncryptionKey();
    this.tokenPath = process.env.GMAIL_TOKEN_PATH || './encrypted_token.json';
    // Use absolute path to fix the module loading issue
    this.credentialsPath = path.resolve(process.env.GMAIL_CREDENTIALS_PATH || './client_secret.json');
  }

  generateEncryptionKey() {
    return crypto.randomBytes(32).toString('hex');
  }

  // Backward compatible encryption that works with your main server
  encryptToken(token) {
    try {
      // Try the new GCM method first (for newer Node.js versions)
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
    } catch (error) {
      // Fallback to the legacy method (which your main server can still decrypt)
      console.log('Using legacy encryption method for compatibility...');
      const cipher = crypto.createCipher('aes-256-cbc', this.encryptionKey);
      let encrypted = cipher.update(JSON.stringify(token), 'utf8', 'hex');
      encrypted += cipher.final('hex');
      return encrypted;
    }
  }

  async authenticate() {
    try {
      console.log('🔐 Starting Gmail OAuth2 setup...');
      console.log(`📁 Using credentials: ${this.credentialsPath}`);
      
      // Verify file exists before attempting authentication
      if (!fs.existsSync(this.credentialsPath)) {
        throw new Error(`Credentials file not found at: ${this.credentialsPath}`);
      }
      
      // Verify file is readable and valid JSON
      const credentialsContent = fs.readFileSync(this.credentialsPath, 'utf8');
      JSON.parse(credentialsContent); // Will throw if invalid JSON
      
      console.log('✅ Credentials file verified');
      console.log('🌐 Opening browser for authentication...');
      
      // Call authenticate with absolute path
      const auth = await authenticate({
        scopes: SCOPES,
        keyfilePath: this.credentialsPath,
      });

      if (auth) {
        console.log('✅ Authentication successful!');
        
        // Get tokens
        const tokens = auth.credentials;
        
        // Encrypt and save tokens using fallback-compatible method
        const encryptedToken = this.encryptToken(tokens);
        
        // Save as string if it's the legacy format, or as JSON if it's the new format
        if (typeof encryptedToken === 'string') {
          fs.writeFileSync(this.tokenPath, encryptedToken);
        } else {
          fs.writeFileSync(this.tokenPath, JSON.stringify(encryptedToken, null, 2));
        }
        
        console.log(`🔐 Token encrypted and saved to: ${this.tokenPath}`);
        
        // Save encryption key to .env if not exists
        if (!process.env.ENCRYPTION_KEY) {
          const envContent = fs.existsSync('.env') ? fs.readFileSync('.env', 'utf8') : '';
          if (!envContent.includes('ENCRYPTION_KEY')) {
            fs.appendFileSync('.env', `\nENCRYPTION_KEY=${this.encryptionKey}\n`);
            console.log('🔑 Encryption key saved to .env file');
          }
        }
        
        console.log('🎉 Gmail OAuth2 setup complete!');
        console.log('');
        console.log('Next steps:');
        console.log('1. Run: npm start');
        console.log('2. Test your Gmail MCP server');
        
        return true;
      } else {
        throw new Error('Authentication failed - no credentials received');
      }
    } catch (error) {
      console.log('❌ Authentication failed:', error.message);
      console.log('');
      console.log('Troubleshooting tips:');
      console.log('1. Make sure you have a valid client_secret.json file');
      console.log('2. Check your Google Cloud Console OAuth2 settings');
      console.log('3. Ensure your app is configured for "Desktop Application"');
      console.log('4. Try regenerating your OAuth2 credentials');
      console.log('5. Make sure you have @google-cloud/local-auth installed:');
      console.log('   npm install @google-cloud/local-auth');
      return false;
    }
  }
}

// Run the authentication setup
const authSetup = new AuthSetup();
authSetup.authenticate().then(success => {
  if (success) {
    console.log('🚀 Ready to start Gmail MCP server!');
  } else {
    console.log('💥 Setup failed. Please check the errors above.');
    process.exit(1);
  }
});