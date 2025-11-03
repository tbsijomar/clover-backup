# Lark MCP Demo / Lark MCP Intelligent Assistant Bot Demo

[Quick Start](https://open.feishu.cn/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot)

## Project Overview

Lark AI  Demo ，MCP(Model Context Protocol)

This is an intelligent assistant bot demo project based on Lark Open Platform and AI models, integrating MCP (Model Context Protocol) to provide users with intelligent conversation and tool calling capabilities.


## Project Architecture

```
src/
├── app.ts                 # Application entry
├── config/
│   └── index.ts          # Configuration management
├── controller/
│   └── chat.ts           # Chat controller
├── provider/             # Provider abstraction layer
│   ├── lark.ts           # Lark platform implementation
│   └── type.ts           # Type definitions
├── service/              # Core service layer
│   ├── agent.ts          # AI agent service
│   ├── context.ts        # Context management
│   ├── lark.ts           # Lark API service
│   └── mcp.ts            # MCP client service
├── util/                 # Utility functions
│   ├── index.ts          # Common utilities
│   └── message.ts        # Message processing
└── prompt/
    └── index.ts          # System prompts
```

### Architecture Description

```mermaid
graph TB
    A[User] --> B[Lark/Lark Client]
    B --> C[WebSocket/WebSocket Connection]
    C --> D[Chat Controller]
    D --> E[Context Service]
    D --> F[Agent Service]
    F --> G[AI Model]
    F --> H[MCP Client]
    H --> I[LarkAPI/Lark API]
    E --> J[User State Management]
    I --> K[Lark Open Platform]
```

## Installation and Configuration

### Prerequisites

- Node.js >= 20.0.0
- npm >= 8.0.0 yarn >= 1.22.0
- Lark Open Platform Application
- AI Model API Access

### 1. Clone Project

```bash
git clone https://github.com/larksuite/lark-samples
cd mcp_larkbot_demo/nodejs
```

### 2. Install Dependencies

```bash
npm install
```

### 3. Environment Configuration

`.env` Create `.env` file and configure the following environment variables:

```env
# Lark Application Configuration
APP_ID=your_app_id
APP_SECRET=your_app_secret
LARK_DOMAIN=https://open.feishu.cn # https://open.larksuite.com For Lark users please use https://open.larksuite.com

# AI Model Configuration
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o
OPENAI_API_KEY=your_api_key

# Server Configuration
PORT=3000
```

### 4. Feishu/Lark Application Configuration

1. **Create an app**
   - [Lark](https://open.larksuite.com/app)
   - Create a new built-in app in the [Lark Developer](https://open.larksuite.com/app)
2. **Bot Configuration**
   - Enable bot functionality

3. **Permission Configuration**

   - Add necessary API permissions
     ```json
     {
       "scopes": {
         "tenant": [
           "im:message:send_as_bot",
           "im:message:readonly",
           "contact:user.id:readonly",
           "im:message.group_at_msg:readonly",
           "im:message.p2p_msg:readonly"
         ],
         "user": [
           "im:chat:read",
           "im:chat.members:read",
           "im:message:readonly",
           "wiki:wiki:readonly",
           "docx:document:readonly",
           "docx:document:create",
           "search:docs:read",
           "docs:document:import",
           "docs:document.media:upload",
           "docs:permission.member:create",
           "base:app:create",
           "base:table:create",
           "base:table:read",
           "base:field:read",
           "base:record:retrieve",
           "base:record:create",
           "base:record:update",
           "contact:user.id:readonly"
         ]
       }
     }
     ```

   - OAuth  URL: `http://localhost:3000/callback`

4. **Event Subscription**

   - Before subscribing to events, please start the service first.
   - **Choose Connection Mode**:
     - **Persistent Connection (Recommended)**: Recommended for Feishu users.
     - **Webhook**: For Lark users or environments that do not support persistent connections.
       - **Configure Webhook URL**:
         - Lark （[ngrok](https://ngrok.com/download)）
         - Since your local service cannot be accessed directly by the Lark platform, you need to use a NAT traversal tool (e.g., [ngrok](https://ngrok.com/download)) to create a publicly accessible URL for your local service.
         - `http://<your_public_domain>/webhook/event`。
         - In the "Event Subscription" page of the developer console, configure the request URL to `http://<your_public_domain>/webhook/event`.
   - **Add Event Subscriptions**:
     - `im.message.receive_v1`。
     - Subscribe to the events required by the bot, such as `im.message.receive_v1`.

5. **Publish the app**

## Usage

### Start Service

- **Persistent Connection Mode (Recommended)**

  ```bash
  npm run dev
  ```

- **Webhook Mode**

  Lark, Webhook：
  If your Lark environment does not support persistent connections, or you want to use Webhook mode, please use the following command to start the service:

  ```bash
  npm run dev:webhook
  ```

### Customizing Tools

`src/service/mcp.ts`

If you need to customize the enabled toolset, you can directly modify the `src/service/mcp.ts` file. In this file, you will find commented-out tool configuration code. Uncomment it and modify it according to your needs.

By modifying the string after the `-t` parameter, you can specify different tools to load.

### Interacting with the Bot

Lark：
After starting the service, you can find your bot in Lark and start a conversation. For example, you can send:

> Help me create a Bitable named "Project Tasks" with the columns "Task Name", "Assignee", and "Due Date".

The bot will then call the appropriate tool to create the table for you.

### User Interaction Flow

1. **Lark** **Add the Bot**: Add your bot application in Feishu/Lark.
2. **Send a Message**: Send any message to the bot.
3. **Authorize via OAuth**: Click the login link sent by the bot to complete the OAuth authorization.
4. **Start Chatting**: After a successful login, you can start chatting with the AI assistant.

### Special Commands

- `/clear` - Clear the current user's conversation context

## Core Components

### (ChatController)

Responsible for coordinating multiple chat providers, handling message routing and user authentication flow.

### AI (AgentService)

Manages AI model conversation generation, handles tool calls and streaming response updates.

### (ContextService)

Maintains user conversation history, authentication state, and MCP client connections.

### Lark (LarkService)

Lark API 
Encapsulates Lark Open Platform API calls, provides message sending, user info retrieval, etc.

### MCP (MCPClientService)

Creates and manages MCP client connections, provides tool calling functionality.

## Troubleshooting

### Common Issues

**Q:  The bot does not respond to messages**
A: Check the WebSocket connection status of your service and ensure you have correctly subscribed to events like `im.message.receive_v1` in the developer console.

**Q: OAuth authorization fails**
A: Verify that `APP_ID` and `APP_SECRET` in your `.env` file are correct, and that the redirect URL configured in the developer console (`http://localhost:3000/callback`) matches the code.

**Q:  AI responses are slow**
A: Check the network connection between your server and the AI model API (`OPENAI_BASE_URL`). If it's a network issue, consider changing your server location or using a proxy.

**Q: Tool calls fail**
A: Ensure the MCP client is connected correctly and check if the bot's API permissions include all scopes required by the tools.