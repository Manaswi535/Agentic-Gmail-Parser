import fs from 'fs';
import { google } from 'googleapis';
import dotenv from 'dotenv';

dotenv.config();

async function testAuth() {
  try {
    console.log('Testing file read...');
    
    // Test if we can read the file
    const credentialsPath = './client_secret.json';
    const credentials = JSON.parse(fs.readFileSync(credentialsPath, 'utf8'));
    console.log('✅ File read successfully');
    console.log('Project ID:', credentials.installed.project_id);
    
    // Test OAuth2 setup
    const { client_secret, client_id, redirect_uris } = credentials.installed;
    const oAuth2Client = new google.auth.OAuth2(client_id, client_secret, redirect_uris[0]);
    console.log('✅ OAuth2 client created');
    
    // Generate auth URL
    const authUrl = oAuth2Client.generateAuthUrl({
      access_type: 'offline',
      scope: ['https://www.googleapis.com/auth/gmail.readonly']
    });
    
    console.log('✅ Auth URL generated');
    console.log('Visit this URL to authorize the app:');
    console.log(authUrl);
    
  } catch (error) {
    console.error('Error:', error.message);
  }
}

testAuth();