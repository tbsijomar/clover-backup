Develop OpenAPI MCP smart assistant - MCP - Documentation - Lark Developer
===============
[![Image 1: lark](https://lf-package-sg.larksuitecdn.com/obj/lark-static-sgsaas/lark/open/doc/frontend/images/09315cac72a0d8cc9d600f399b22aa48.svg)](https://open.larksuite.com/?lang=en-US)
* [Customer Stories](https://open.larksuite.com/solutions?lang=en-US)
* [Documentation](https://open.larksuite.com/document)
* [Changelog](https://open.larksuite.com/changelog)
* [App Directory](https://app.larksuite.com/?lang=en-US)
* [Developer Console](https://open.larksuite.com/app?lang=en-US)
Login
* [Home](https://open.larksuite.com/document/home/index)
* [Developer Guides](https://open.larksuite.com/document/client-docs/intro)
* [Server API](https://open.larksuite.com/document/server-docs/getting-started/getting-started)
* [Client API](https://open.larksuite.com/document/client-docs/h5/)
* [MCP](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_introduction)
[API Explorer](https://open.larksuite.com/api-explorer?from=op_doc_tab&)[Developer tutorials](https://open.larksuite.com/document/home/course)
Search content
OpenAPI MCP Integration
[OpenAPI MCP overview](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_introduction)
Agent Development Demo
[Develop OpenAPI MCP smart assistant](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot)
[Develop agent based on OpenAPI MCP](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/quick-start-guides/quick-integration-with-openapi-mcp)
[(Recommended) Call Lark MCP Server in Remote Mode (Beta)](https://open.larksuite.com/document/mcp_open_tools/call-feishu-mcp-server-in-remote-mode)
[Install and use OpenAPI MCP locally](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation)
[Advanced configuration](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/advanced-configuration)
[FAQs](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/use_cases)
Development document search MCP Integration
[MCP](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_introduction)[OpenAPI MCP Integration](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_introduction)[Agent Development Demo](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot)
Develop OpenAPI MCP smart assistant
Develop OpenAPI MCP smart assistant
===================================
Copy Page
Last updated on 2025-10-14
The contents of this article
[Code sample](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#1a8dee46 "Code sample")
[Supported capabilities](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#be26c937 "Supported capabilities")
[Effect](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#6ebc2674 "Effect")
[Preparations](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#75fc772b "Preparations")
[Procedure](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#42b6d092 "Procedure")
[Step 1: Create and configure the app](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#f6297b65 "Step 1: Create and configure the app")
[Step 2: Download the sample code and configure the .env file](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#8f1aadc0 "Step 2: Download the sample code and configure the .env file")
[Step 3: Install dependencies and start the project](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#e34ae167 "Step 3: Install dependencies and start the project")
[Step 4: Add events](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#1259dd7f "Step 4: Add events")
[Step 5: Publish the app](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#2da70a59 "Step 5: Publish the app")
[Experience the demo](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#7d54814d "Experience the demo")
[FAQs](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#2d7f6d58 "FAQs")
[Authorization fails when clicking the user authorization login link?](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#1123d876 "Authorization fails when clicking the user authorization login link?")
[Still prompted with insufficient permissions after enabling permissions in the developer console?](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#5785f383 "Still prompted with insufficient permissions after enabling permissions in the developer console?")
[How to add more capabilities to the Bot Demo/How to enable custom toolset?](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#8c752aff "How to add more capabilities to the Bot Demo/How to enable custom toolset?")
Develop OpenAPI MCP smart assistant
===================================
This tutorial is based on the OpenAPI MCP tool, helping you quickly implement an OpenAPI MCP smart assistant Bot. This Bot can interact with users to call the OpenAPI MCP tool, completing automated tasks such as Lark Docs processing and calendar scheduling.
Code sample
-----------
This tutorial provides sample code based on Node.js (MCP Larkbot Demo). You can visit [GitHub](https://github.com/larksuite/lark-samples/tree/main/mcp_larkbot_demo/nodejs) to obtain the project.
Supported capabilities
----------------------
The smart assistant bot by default enables the APIs in the `preset.default` toolset. For details, refer to the [preset toolset](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/advanced-configuration#7f0f2ab1). Additionally, the Bot by default uses the **user identity** access token, meaning it will call the interface with the current **user identity**, thus filtering out API tools in the `preset.default` toolset that do not support `user_access_token`.
Effect
------
The following example uses the claude-3.7-sonnet to demonstrate the effect of using the Bot Demo:
| Example | Create a Base and add specified columns | Get document content |
| --- | --- | --- |
| Requirement | Create a Base named "Project Tasks" with columns for "Task Name", "Responsible Person", and "Deadline". | Summarize the content of this document: https://www.feishu.cn/docx/EHumdbHVgoUMEixnAgOcQ2conXc |
| Effect | ![Image 2](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/ee0c835252966fe56141a6790b1c4b63_yK2tLatGfo.gif?height=952&lazyload=true&width=1540) | ![Image 3](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/2b4edf1d05116450b0a60224e1e2c04a_JjptsEwdyv.gif?height=952&lazyload=true&width=1540) |
Preparations
------------
Before starting the steps in this tutorial, you need to complete the following preparations:
* Have access to the AI model OpenAI API for configuring the `OPENAI_API_KEY`, `OPENAI_MODEL`, and `OPENAI_BASE_URL` parameters. This tutorial uses claude-3.7-sonnet as an example. To understand how to obtain the parameters, refer to [Compatible with OpenAI API](https://docs.byteplus.com/en/docs/ModelArk/1330626).
* Prepare a Node.js development environment for running the sample code based on Node.js. The environment requirements are as follows, and installation can be referred to [Node.js](https://nodejs.org/).
* Node.js version greater than or equal to v20.0.0
* npm version greater than or equal to v8.0.0
Procedure
---------
This section introduces the overall steps for developing the MCP smart assistant Bot.
### Step 1: Create and configure the app
This step explains how to create an app and configure specified capabilities, permissions, and redirect URLs for the app. It is recommended that you [create a new enterprise](https://www.feishu.cn/hc/zh-CN/articles/360043741453-%E5%88%9B%E5%BB%BA%E4%BC%81%E4%B8%9A), create an app in the new enterprise, and add permissions to achieve permission exemption.
1. Log in to the Lark [Developer console](https://open.larksuite.com/app).
2. Click to create a **Custom App**, fill in the **Name** and **App Description**, and click **Create**.
3. Refer to the following table to configure the app.
| Configuration item | Steps | Illustration |
| --- | --- | --- |
| Add app capability: Bot | On the **App Capabilities > Add App Capability** page, add the **Bot** capability. | ![Image 4: image.png](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/9dee9583d7a19e51503937c69cee7d2d_xWqlVbtYlC.png?height=906&lazyload=true&width=2836) |
| Apply for permissions: * **App identity permissions**: Basic permissions for the app to send messages * **User identity permissions**: User identity permissions required by the API tools enabled by default in the OpenAPI MCP tool | 1. On the **Development Configuration**>**Permission Management** page, click the **Batch Import/Export Permissions** button. 2. In the pop-up window, paste the following permissions, then click **Next, Confirm New Permissions**>**Apply for Activation**. `{ "scopes": { "tenant": [ "im:message:send_as_bot", "im:message:readonly", "contact:user.id:readonly", "im:message.group_at_msg:readonly", "im:message.p2p_msg:readonly" ], "user": [ "im:chat:read", "im:chat.members:read", "im:message:readonly", "wiki:wiki:readonly", "docx:document:readonly", "docx:document:create", "search:docs:read", "docs:document:import", "docs:document.media:upload", "docs:permission.member:create", "base:app:create", "base:table:create", "base:table:read", "base:field:read", "base:record:retrieve", "base:record:create", "base:record:update", "contact:user.id:readonly" ] }}`If the **user permissions** you want to activate are not exactly the same as the following permissions, you need to modify the OAuth authorization scope configuration in the sample code `nodejs\src\config\index.ts` file to ensure that the activated **user permissions** are consistent with the OAuth authorization scope in the code. Otherwise, the user permissions activated here will be invalid due to authentication failure. | ![Image 5: image.png](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/48ddfd385bcf770c825965764a5150ec_OksJMtjk49.png?height=1572&lazyload=true&width=2942)![Image 6](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/72565f615291ddee65acdd7aea09feb0_59lCWasavd.png) |
| **Security Settings - Redirect URL** | 1. Click **Security Settings** in the left navigation bar. 2. In the **Redirect URL** section, enter the following URL and click **Add**.`http://localhost:3000/callback` | ![Image 7: image.png](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/51b281e4576f0df15e097a4cefba5f1d_V4yV33fTda.png?height=478&lazyload=true&width=2210) |
### Step 2: Download the sample code and configure the `.env` file
1. Click the link here to download the Node.js sample code and navigate to the `nodejs` folder. You can also use the Git command to clone the GitHub project:
`git clone https://github.com/larksuite/lark-samplescd mcp_larkbot_demo/nodejs`
2. Inside the `nodejs` folder, create a file named `.env` and paste and configure the following environment variables. You can also directly modify and rename the existing `.env.example` file to `.env`. A configuration example is shown below:
`# App configuration exampleAPP_ID=cli_a8f75e4d91****** # The App ID of the app you createdAPP_SECRET=RekOQ8EV14shNMtZokRAmdmlab****** # The App Secret of the app you createdLARK_DOMAIN=https://open.larksuite.com # Lark domain, keep unchanged# Choose one of the following OpenAI API configurations# Remote Ark configuration exampleOPENAI_API_KEY=jgzRNvqN526pkr5IlZ3iXLTs********_GPT_AK OPENAI_MODEL=gcp-claude37-sonnet OPENAI_BASE_URL=https://search-va.byteintl.net/gpt/openapi/online/v2/crawl/openai/deployments# Local Ollama configuration exampleOPENAI_API_KEY=your_openai_api_key # Ollama does not validate thisOPENAI_MODEL=qwen2:7bOPENAI_BASE_URL=http://localhost:11434/v1# Server configurationPORT=3000 # Server configuration, can remain unchanged`
### Step 3: Install dependencies and start the project
1. Navigate to the `nodejs` folder and install the project dependencies:
`npm install`
2. Start the service:
`npm run dev:webhook`
The successful startup output is shown below:
![Image 8](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/635bdb10bfa82ccd6f840055702fcb93_Hem8jn1Wao.png?height=1222&lazyload=true&maxWidth=524&width=2086)
### Step 4: Add events
After successfully starting the project and establishing a long connection in the previous step, you can configure the event subscription method and add events in the Developer console. In this tutorial, you need to add the [Receive Message](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/im-v1/message/events/receive) event (`im.message.receive_v1`) for the app. The steps are as follows:
1. On the **Development Configuration > Events & Callbacks > Event Configuration** page, edit the **Subscription mode**.
2. Select **Send notifications to developer's server**，enter a URL to subscribe to events, and click **Save**.
The Lark platform cannot access your local service directly. You will need to expose it via a publicly accessible URL.
![Image 9](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/39e9f81f256dbd0ba1a9183a8f149dfd_gy2mtVeGtZ.png?height=958&lazyload=true&maxWidth=500&width=1712)
1. In the **Added Events** section, click **Add Event** and add the **Receive Message** event.
### Step 5: Publish the app
The app must be published for the configurations to take effect. The publishing steps are as follows:
1. On the app's **Version Management & Release** page, click **Create Version**.
![Image 10](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/acdcd9396bed207381f158eae56302f0_iutRzazck5.png?height=1270&lazyload=true&maxWidth=624&width=2882)
2. On the **Version Details** page, configure the following app information and click **Save**:
1. **App Version Number**: A custom version number displayed to users. For the first release, you can set a version number such as `1.0.0`. Subsequent iteration version numbers must be higher than the previous one.
2. **Update Notes**: Details of the current app update, which will be displayed in the app's update log.
3. **App Capabilities**, **Permission Changes**: Review and ensure that the changes meet expectations.
4. **Available Scope**: The app's available scope. Click **Edit** to manually adjust this scope.
5. **Reason for Application**: A custom reason for publishing the app, which will be reviewed by the approver.
3. In the pop-up dialog, click **Confirm Release**.
4. The enterprise administrator will receive a notification. Once approved, the app will be successfully published. You can also [create a new enterprise](https://www.feishu.cn/hc/zh-CN/articles/360043741453-%E5%88%9B%E5%BB%BA%E4%BC%81%E4%B8%9A), create an app within the new enterprise, and add permissions to achieve permission-free approval.
Experience the demo
-------------------
After the app is published and the project is started, you can open the intelligent assistant Bot in the Lark client and interact with the Bot to experience the Demo.
1. Search for the created app in the Lark client and send a message. For example: `Find any wiki docs whose title contains "mcp"`.
2. After the service is started and the first message is received, the Bot will send an authorization login link. Click the link and complete the authorization on the page.
3. After obtaining user authorization, the bot will automatically call the tool to search for relevant documentation for you.
![Image 11](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/9363b6e26e9f9a97563badd939ae3a4a_3tVXetnDzx.png?height=1680&lazyload=true&maxWidth=424&width=1344)
4. You can continue the conversation by entering other requests, and the bot app will automatically call the corresponding tools to fulfill them. For example:
* Example 1: `Sumarize the scenarios and benefits of remote mode`
![Image 12](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/da6db320bdd0ce29624cf953c705a5ae_rr9tTJTVD6.png?height=4028&lazyload=true&maxWidth=424&width=1336)
* Example 2: `How to enable this MCP remote mode feature`
![Image 13](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/3b0dbb5e2ba76075389c653c230e2a0e_OOrBGDO5o6.png?height=1750&lazyload=true&maxWidth=424&width=1394)
5. To clear the context of the current conversation, enter the `/clear` command.
![Image 14](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/bd10389b315e679bc2c0d0c41f3fae95_wUdxsG9y9K.png?height=194&lazyload=true&maxWidth=424&width=816)
FAQs
----
### Authorization fails when clicking the user authorization login link?
When interacting with the Bot, if the authorization link sent by the Bot does not display the following successful login page, please follow these steps to troubleshoot:
* Ensure that the `APP_ID` and `APP_SECRET` in the `.env` file are correctly configured.
* Confirm that the redirect URL configured in the Developer console is `http://localhost:3000/callback`.
* Ensure that only one service is running at a time:
* For Windows users, you can check processes in **Task Manager**.
* For macOS/Linux users, you can check processes in **Activity Monitor** or use the `ps aux` command.
* Restart your computer and try again.
### Still prompted with insufficient permissions after enabling permissions in the developer console?
Please follow these steps to troubleshoot:
1. Ensure that the app has been published after enabling permissions in the Developer console. A published app will display "All current changes have been published".
2. In the sample code, locate the `mcp_larkbot_demo/nodejs/src/config/index.ts` file, specifically the **OAuth Authorization Scope** section. Ensure that the permissions here match the **User Permissions** enabled in the Developer console. Otherwise, the enabled user permissions will be invalid due to authorization failure.
![Image 15](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/72565f615291ddee65acdd7aea09feb0_9JYM6GPxuC.png?height=810&lazyload=true&maxWidth=424&width=635)
3. After modifying the sample code, stop the service, restart it, and authorize again.
### How to add more capabilities to the Bot Demo/How to enable custom toolset?
The Bot Demo by default enables the APIs in the `preset.default` toolset. For details, refer to the [preset toolset](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/advanced-configuration#7f0f2ab1). Additionally, the Demo uses the user identity access token by default, meaning it will call the APIs with the current user's identity, thus filtering out the API tools in the `preset.default` toolset that do not support `user_access_token`.
To customize tools or toolsets, follow these steps:
1. Go to the `nodejs\src\service\mcp.ts` file, and at line 53, modify the code as per the comments to customize tools or toolsets. The following example sets the toolset to the calendar API toolset. Refer to the [preset toolset](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/advanced-configuration#7f0f2ab1) to understand the supported APIs.
* Refer to [tools](https://github.com/larksuite/lark-openapi-mcp/tree/main/docs) to pass the **MCP tool name** corresponding to the tool.
* Refer to the [preset toolset](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/advanced-configuration#7f0f2ab1) to pass the preset toolset name.
* Multiple parameter values (including individual API tools and preset toolset names) can be passed simultaneously, separated by commas.
* This method is a full overwrite, meaning it will overwrite the default enabled API tools and only enable the API tools included in `-t`.
`let args = [ '-y', '@larksuiteoapi/lark-mcp', 'mcp', '-a', config.lark.appId, '-s', config.lark.appSecret, '-d', config.lark.domain, '-t', // MCP tool or toolset to be enabled 'preset.calendar.default', // Add the preset calendar API toolset here. It will overwrite the default enabled API tools and only enable the API tools included in `-t`];`
2. Based on the enabled tools and toolsets, go to the corresponding API documentation to understand the permissions that need to be enabled. For example, for the `preset.calendar.default` toolset, the included interfaces are:
* calendar.v4.calendarEvent.create: [Create calendar event](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/calendar-v4/calendar-event/create)
* calendar.v4.calendarEvent.patch: [Update calendar event](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/calendar-v4/calendar-event/patch)
* calendar.v4.calendarEvent.get: [Get calendar event](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/calendar-v4/calendar-event/get)
* calendar.v4.freebusy.list: [Query free/busy information of the primary calendar](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/calendar-v4/freebusy/list)
* calendar.v4.calendar.primary: [Query primary calendar information](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/calendar-v4/calendar/primary)
3. By reviewing the API documentation, the permissions that need to be enabled are:
`calendar:calendar;calendar:calendar:read`
4. Go to the [Developer console](https://open.larksuite.com/app) to enable application and user identity permissions for the app, and publish the app:
5. In the sample code, locate the "OAuth authorization scope" in the `mcp_larkbot_demo/nodejs/src/config/index.ts` file, and add the `calendar:calendar;calendar:calendar:read` permissions.
![Image 16](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/5e3121bf91bec6b0f833ae0746ab6167_Fumw31udc5.png?height=887&lazyload=true&maxWidth=417&width=583)
6. Restart the service. After completing user authorization, interact with the Bot to verify the effect.
Feedback
[Previous:OpenAPI MCP overview](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_introduction)[Next:Develop agent based on OpenAPI MCP](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/quick-start-guides/quick-integration-with-openapi-mcp)
Need help with a problem?
Submit feedback
Please log in first before exploring any API.
Log In
RUN[Go to API Explorer](https://open.larksuite.com/api-explorer?from=op_doc&)
Need help with a problem?
Submit feedback
The contents of this article
[Code sample](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#1a8dee46 "Code sample")
[Supported capabilities](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#be26c937 "Supported capabilities")
[Effect](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#6ebc2674 "Effect")
[Preparations](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#75fc772b "Preparations")
[Procedure](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#42b6d092 "Procedure")
[Step 1: Create and configure the app](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#f6297b65 "Step 1: Create and configure the app")
[Step 2: Download the sample code and configure the .env file](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#8f1aadc0 "Step 2: Download the sample code and configure the .env file")
[Step 3: Install dependencies and start the project](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#e34ae167 "Step 3: Install dependencies and start the project")
[Step 4: Add events](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#1259dd7f "Step 4: Add events")
[Step 5: Publish the app](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#2da70a59 "Step 5: Publish the app")
[Experience the demo](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#7d54814d "Experience the demo")
[FAQs](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#2d7f6d58 "FAQs")
[Authorization fails when clicking the user authorization login link?](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#1123d876 "Authorization fails when clicking the user authorization login link?")
[Still prompted with insufficient permissions after enabling permissions in the developer console?](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#5785f383 "Still prompted with insufficient permissions after enabling permissions in the developer console?")
[How to add more capabilities to the Bot Demo/How to enable custom toolset?](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot#8c752aff "How to add more capabilities to the Bot Demo/How to enable custom toolset?")