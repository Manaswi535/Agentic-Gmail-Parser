import fs from 'fs';
import { google } from 'googleapis';
import http from 'http';
import { URL } from 'url';
import crypto from 'crypto';

const SCOPES = ['https://www.googleapis.com/auth/gmail.readonly', 'https://www.googleapis.com/auth/gmail.send'];

async function simpleSetup() {
  try {
    // Read credentials
    const credentials = JSON.parse(fs.readFileSync('./client_secret.json', 'utf8'));
    const { client_secret, client_id, redirect_uris } = credentials.installed;
    
    const oAuth2Client = new google.auth.OAuth2(client_id, client_secret, redirect_uris[0]);
    
    // Generate auth URL
    const authUrl = oAuth2Client.generateAuthUrl({
      access_type: 'offline',
      scope: SCOPES,
    });
    
    console.log('🔐 Authorize this app by visiting this url:');
    console.log(authUrl);
    console.log('\n📋 After authorization, you will be redirected to localhost.');
    console.log('Copy the FULL URL from your browser address bar and paste it here:');
    
    // Wait for user input
    process.stdout.write('Paste the redirect URL here: ');
    
    const readline = await import('readline');
    const rl = readline.createInterface({
      input: process.stdin,
      output: process.stdout
    });
    
    rl.question('', async (redirectUrl) => {
      try {
        const url = new URL(redirectUrl);
        const code = url.searchParams.get('code');
        
        if (!code) {
          throw new Error('No authorization code found in URL');
        }
        
        const { tokens } = await oAuth2Client.getToken(code);
        
        // Encrypt and save token
        const encryptionKey = crypto.randomBytes(32).toString('hex');
        const cipher = crypto.createCipher('aes-256-cbc', encryptionKey);
        let encrypted = cipher.update(JSON.stringify(tokens), 'utf8', 'hex');
        encrypted += cipher.final('hex');
        
        fs.writeFileSync('./encrypted_token.json', encrypted);
        
        console.log('✅ Token saved successfully!');
        console.log('🔑 Add this to your .env file:');
        console.log(`ENCRYPTION_KEY=${encryptionKey}`);
        
        rl.close();
      } catch (error) {
        console.error('❌ Error:', error.message);
        rl.close();
      }
    });
    
  } catch (error) {
    console.error('❌ Setup failed:', error.message);
  }
}

simpleSetup();