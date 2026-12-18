# Courier Web Inbox Popup Menu

![Screenshot](../../../assets/popup-menu.png)

## Run the app

There are two main ways to run the app:

### Option 1: VS Code Launch Configuration

- Open the Run and Debug panel in VS Code (⌘⇧D / Ctrl+Shift+D)
- Click the play button ▶️
- Select "Vanilla: Popup Menu" from the dropdown
- When prompted, enter your Courier API key and user ID
- The JWT token will be automatically generated (or regenerated if expired)
- The server will start and automatically open in your browser

### Demo

![Demo: Starting a sample app using the VS Code Launch Configuration](../../../assets/launcher-video.gif)

### Option 2: Command Line

You need Node.js. The page reads a user ID and a JWT, which `launch-sample.js` injects when it serves the page (a plain static server cannot do this).

1. Generate a JWT for your user. Your backend should call Courier's [issue-token endpoint](https://www.courier.com/docs/api-reference/authentication/create-a-jwt); for a quick test, fill in `COURIER_API_KEY` and `COURIER_GENERATE_JWT_USER_ID` in `server/.env` and run the cURL sample from the project root:
   ```bash
   bash server/curl/generate-jwt.sh
   ```
   Copy the `token` value from the response.

2. Create a `.env` file in this directory:
   ```
   COURIER_USER_ID=your_user_id
   COURIER_JWT=your_jwt_token
   ```
   Use the same user ID you generated the JWT for.

3. From this directory, start the server:
   ```bash
   node ../launch-sample.js
   ```
   It serves the page at http://localhost:8000 (or the next free port) and opens it in your browser. Add `--no-open` to skip opening the browser.

## Documentation

For complete reference documentation, see the [Courier Inbox Web Components documentation](https://www.courier.com/docs/sdk-libraries/courier-ui-inbox-web).

