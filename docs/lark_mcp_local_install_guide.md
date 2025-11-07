Install and use OpenAPI MCP locally - MCP - Documentation - Lark Developer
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
[(Recommended) Call Lark MCP Server in Remote Mode (Beta)](https://open.larksuite.com/document/mcp_open_tools/call-feishu-mcp-server-in-remote-mode)
[Install and use OpenAPI MCP locally](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation)
[Advanced configuration](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/advanced-configuration)
[FAQs](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/use_cases)
Development document search MCP Integration
[MCP](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_introduction)[OpenAPI MCP Integration](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_introduction)
Install and use OpenAPI MCP locally
Install and use OpenAPI MCP locally
===================================
Copy Page
Last updated on 2025-07-28
The contents of this article
[Usage restrictions](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#ce3946c1 "Usage restrictions")
[Preparations](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#75fc772b "Preparations")
[Creating a Lark app](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#73418458 "Creating a Lark app")
[Install Node.js](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#64a62e2b "Install Node.js")
[Install OpenAPI MCP](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#1bb5cad4 "Install OpenAPI MCP")
[Use OpenAPI MCP](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#d1a17bd0 "Use OpenAPI MCP")
[FAQ](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#c12d6bc5 "FAQ")
[Which OpenAPIs are enabled by default in the MCP tool?](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#6f8952d9 "Which OpenAPIs are enabled by default in the MCP tool?")
[How to enable a specified OpenAPI?](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#1a7204ad "How to enable a specified OpenAPI?")
[Does user authentication support automatic refresh upon expiration?](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#513687f0 "Does user authentication support automatic refresh upon expiration?")
Install and use OpenAPI MCP
===========================
This article introduces how to install and use the OpenAPI MCP tool within AI tools (use [Cursor](https://www.cursor.com/) as an example).
Usage restrictions
------------------
By default, OpenAPI MCP only enables certain OpenAPIs of the Lark Open Platform, while also supporting manual activation of specified OpenAPIs.
It is recommended that you first follow the instructions in this article to complete the installation and experience of the MCP tool step by step. Then, based on your own needs, select and enable the specified OpenAPIs to suit your business. For the list of OpenAPIs enabled by default and how to enable specified OpenAPIs, please refer to the **FAQ** section of this article.
Preparations
------------
### Creating a Lark app
Before using the MCP tool, you need to create a Lark app.
1. Log in to the [Lark Developer Console](https://open.larksuite.com/app).
2. In the **Custom Apps** tab, click **Create Custom App**.
3. Set the application name, description, icon, and click **Create**.
For detailed configuration instructions for enterprise custom apps, see [Creating an custom app](https://open.larksuite.com/document/home/introduction-to-custom-app-development/self-built-application-development-process).
4. On the **Credentials & Basic Info** page of the application, save the **Credentials** (**App ID** and **App Secret**) for later use.
![Image 2](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/609a45eeb496a28aeb5736b7d380e0d8_scjkuul3Ri.png?height=340&lazyload=true&maxWidth=600&width=2612)
5. On the application's **Add Features** page, add app capabilities as needed.
For example, if you need the AI to send messages to specified users, you need to add the **Bot** capability.
![Image 3](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/a43ff20f7b8dd2951cab13f7ae372d8f_tdyiQcofEf.png?height=984&lazyload=true&maxWidth=600&width=2814)
6. On the application's **Permissions & Scopes** page, click to enable permissions according to your business needs.
For example, if you need to call the [Send message](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/im-v1/message/create) API as an application, you must enable the permissions according to the API documentation. For detailed instructions on permission application, see [Apply for API permissions](https://open.larksuite.com/document/ukTMukTMukTM/uQjN3QjL0YzN04CN2cDN).
The APIs enabled by default in the OpenAPI MCP tool require the application to activate the following permissions. You need to paste the following content into the input box on the **Add permission scopes to app** page to enable the permissions in bulk (note that you should enable permissions separately for application identity and user identity as needed).
`im:chat:create, im:chat, im:message, wiki:wiki, wiki:wiki:readonly, docx:document, bitable:app, drive:drive, docs:document:import, contact:user.id:readonly`![Image 4](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/05660f8a68c2e89101da3823f307a448_LEZ3MljrxA.png?height=1572&lazyload=true&maxWidth=600&width=2942)
7. On the application's **Security Settings**>**Redirect URLs** page, in the **Redirect URLs** area, enter `http://localhost:3000/callback` and click **Add**.
Configure the [Redirect URL](https://open.larksuite.com/document/uYjL24iN/uYjN3QjL2YzN04iN2cDN) for the application. It will be used later for user authorization to obtain the user access token (`user_access_token`). ![Image 5](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/ecb2dc50c0d63e9e922f6020a0786be2_fFuHMebv2u.png?height=478&lazyload=true&maxWidth=600&width=2210)
If there is a **Refresh user_access_token** switch at the bottom of the page, you need to turn it on.
If there is no such switch, no action is needed as it is enabled by default.
![Image 6](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/eae9a18fa44c75e2b3bcd673b1932f0d_0aemJGzOtE.png?height=966&lazyload=true&maxWidth=600&width=1644)
8. After completing the configuration, publish the application to make the configuration effective.
1. On the **Version Management & Release** page of the application, click **Create a version**.
2. After completing the configuration items such as application version number, default capabilities for mobile/desktop, update descriptions, etc., click **Save** at the bottom of the page.
3. In the pop-up dialog, click to confirm the release.
The application will only be published successfully after the enterprise administrator reviews and approves it.
### Install Node.js
Before using the MCP tool, you need to install Node.js in the running environment of the AI tool.
Please ensure that the installed Node version is higher than v20.0.0. It is recommended to use the latest version provided by the [Node.js official website](https://nodejs.org/).
1. Visit the [Node.js official website](https://nodejs.org/).
2. Download and install the LTS version.
After installation, run the following commands to check if the installation was successful.
`node -vnpm -v`
If the installation is successful, the corresponding version numbers will be returned.
![Image 7](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/e8080890bcf53c2002b205167f7c0152_BEZt4H0JZd.png?height=152&lazyload=true&maxWidth=300&width=477)
Install OpenAPI MCP
-------------------
Some AI tools support one-click installation via URL, for example: [![Image 8: Install MCP Server](https://cursor.com/deeplink/mcp-install-dark.svg?height=28&lazyload=true&width=126)](cursor://anysphere.cursor-deeplink/mcp/install?name=lark-mcp&config=eyJjb21tYW5kIjoibnB4IiwiYXJncyI6WyIteSIsIkBsYXJrc3VpdGVvYXBpL2xhcmstbWNwIiwibWNwIiwiLWEiLCJ5b3VyX2FwcF9pZCIsIi1zIiwieW91cl9hcHBfc2VjcmV0Il19)
1. Open the Cursor tool.
2. Open the terminal within the tool.
3. Execute the following command to log in to OpenAPI MCP as a user.
`npx -y @larksuiteoapi/lark-mcp login -a -s -d https://open.larksuite.com/`
Here, `` is the App ID of your Lark application, and `` is the App Secret of your Lark application. You can log in to the [Lark Developer Console](https://open.larksuite.com/app), and on the **Credentials & Basic Info** page of your created custom app details, obtain the **App ID** and **App Secret**.
![Image 9](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/d22728bf1e068e71d34f238a1593f491_IhAPpDUJIR.png?height=356&lazyload=true&maxWidth=600&width=2760)
4. The terminal will echo a user authorization URL. You need to visit that URL within 60 seconds to complete authorization.
![Image 10](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/892caf0da74b70f3fd85064b05bc0c15_lVqJL1NFS4.png?height=133&lazyload=true&maxWidth=600&width=834)
The authorization page looks like the image below. Ensure the user identity is as expected, and click **Authorize** so that the MCP tool can obtain the user access token (`user_access_token`).
![Image 11](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/fda088d30944f5a2cbbfddb2fab3bdf6_8dutBU54K1.png?height=481&lazyload=true&maxWidth=400&width=504)
After successful authorization, the terminal will echo `success`.
5. In the tool settings, select **Tools & Integrations > MCP Tools > Add Custom MCP**.
![Image 12](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/0c8acc0ba1ed55004f18a65648bf53d7_49dcP1GIB8.png?height=1734&lazyload=true&maxWidth=600&width=2944)
6. Replace the default content with the following JSON and save.
`{ "mcpServers": { "lark-mcp": { "command": "npx", "args": [ "-y", "@larksuiteoapi/lark-mcp", "mcp", "-a", "", "-s", "", "-d", "https://open.larksuite.com/", "--oauth" ] } }}`
Here, `` is the App ID of your Lark application, and `` is the App Secret of your Lark application. You can log in to the [Lark Developer Console](https://open.larksuite.com/app), and on the **Credentials & Basic Info** page of your created custom app details, obtain the **App ID** and **App Secret**.
![Image 13](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/d22728bf1e068e71d34f238a1593f491_IhAPpDUJIR.png?height=356&lazyload=true&maxWidth=600&width=2760)
7. After configuration, you need to disable and then re-enable lark-mcp.
![Image 14](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/07d8f515bc35407bed8305b4586a830c_uHPHgwsff7.gif?height=112&lazyload=true&maxWidth=600&width=1212)
When lark-mcp is running normally, it will look like the image below.
![Image 15](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/2ef6e5c630974d802d74bb9e4c32c937_gqYvm6wh5f.png?height=870&lazyload=true&maxWidth=600&width=1374)
Use OpenAPI MCP
---------------
By default, the tool enables only some of the Lark Open Platform OpenAPIs, while also supporting manual activation of specified OpenAPIs. For details, please refer to the **FAQ** section of this document.
1. On the right side of the Cursor tool, open **New Chat**.
![Image 16](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/abea402b28b09ab552b03775070bc398_E2uk8hXcfz.png?height=306&lazyload=true&maxWidth=400&width=962)
Details:
* In the **Add Context** area, select **mcp.json**.
* In the lower-left corner, choose **Agent**.
* For the large model, select **Auto** or manually choose any model (performance may vary among models).
2. In the input box, enter the scenario prompt to experience MCP capabilities.
For example, ask the agent to create a Lark Bitable as the currently logged-in user.
If the operation fails, you can check the agent’s echoed call records to troubleshoot the error.
* A common cause of errors is the application lacking the necessary API permissions.
If the agent returns a URL to enable permissions for the app, you can directly visit that URL to go to the app details page and enable the missing permissions; or you can follow the API documentation (e.g., [Create Bitable](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/bitable-v1/app/create)) to enable the required API permissions for the app.
* After enabling permissions that require review, you need to republish the app to apply the changes.
* If calling APIs with user identity (user_access_token), after enabling new permissions and republishing, you need to log out of MCP and then log in again. For detailed steps, see [After adding user identity API permissions to the application, is it necessary to re-authenticate the login](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/use_cases#4a9c47f0).
![Image 17](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/3b621a4a2485c2b0c120dcbdc830f83b_WaryKqSoAa.png?height=650&lazyload=true&maxWidth=400&width=936)
3. Visit the Bitable link to view the Bitable information.
![Image 18](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/59d61d372d913c6876fc8beef77a0225_V1MBmyFS3F.png?height=1268&lazyload=true&maxWidth=600&width=2942)
FAQ
---
### Which OpenAPIs are enabled by default in the MCP tool?
By default, MCP service enables the following OpenAPI as shown in the table below.
| **API name** | **Function description** | **Required permissions** |
| --- | --- | --- |
| im.v1.chat.create | [Create Chat Group](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/im-v1/chat/create) | Create group (im:chat:create) |
| im.v1.chat.list | [Get List of Groups User or Bot is in](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/im-v1/chat/list) | Obtain and update group information (im:chat) |
| im.v1.chatMembers.get | [Get List of Chat Members](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/im-v1/chat-members/get) | Obtain and update group information (im:chat) |
| im.v1.message.create | [Send Message](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/im-v1/message/create) | Read and send messages in private and group chats (im:message) |
| im.v1.message.list | [Get Conversation History](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/im-v1/message/list) | Read and send messages in private and group chats (im:message) |
| wiki.v2.space.getNode | [Get Knowledge Space Node Information](https://open.larksuite.com/document/ukTMukTMukTM/uUDN04SN0QjL1QDN/wiki-v2/space/get_node) | View, edit, and manage Wiki (wiki:wiki) |
| wiki.v1.node.search | [Search Wiki](https://open.larksuite.com/document/ukTMukTMukTM/uEzN0YjLxcDN24SM3QjN/search_wiki) | View all Wiki (wiki:wiki:readonly) |
| docx.v1.document.rawContent | [Get Raw Text Content of Document](https://open.larksuite.com/document/ukTMukTMukTM/uUDN04SN0QjL1QDN/document-docx/docx-v1/document/raw_content) | Create and edit upgraded Docs (docx:document) |
| drive.v1.permissionMember.create | [Add Collaborator Permission](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/drive-v1/permission-member/create) | View, edit, and manage Wiki (wiki:wiki) |
| docx.builtin.import | Import documents including uploading materials/files, creating import tasks, and querying import task results in three steps. For details, see [File Import Overview](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/drive-v1/import_task/import-user-guide#461aa643) | View, comment, edit and manage Base (bitable:app), View, comment, edit, and manage all files in My Space (drive:drive), View and create document import task (docs:document:import) |
| docx.builtin.search | [Search Cloud Documents](https://open.larksuite.com/document/ukTMukTMukTM/ugDM4UjL4ADO14COwgTN) | View, comment, edit, and manage all files in My Space (drive:drive) |
| bitable.v1.app.create | [Create Multi-dimensional Table](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/bitable-v1/app/create) | View, comment, edit and manage Base (bitable:app) |
| bitable.v1.appTable.create | [Add a Data Table](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/bitable-v1/app-table/create) | View, comment, edit and manage Base (bitable:app) |
| bitable.v1.appTable.list | [List Data Tables](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/bitable-v1/app-table/list) | View, comment, edit and manage Base (bitable:app) |
| bitable.v1.appTableField.list | [List Fields](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/bitable-v1/app-table-field/list) | View, comment, edit and manage Base (bitable:app) |
| bitable.v1.appTableRecord.search | [Search Records](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/bitable-v1/app-table-record/search) | View, comment, edit and manage Base (bitable:app) |
| bitable.v1.appTableRecord.create | [Add Records](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/bitable-v1/app-table-record/create) | View, comment, edit and manage Base (bitable:app) |
| bitable.v1.appTableRecord.update | [Update Records](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/bitable-v1/app-table-record/update) | View, comment, edit and manage Base (bitable:app) |
| contact.v3.user.batchGetId | [Get User ID by Phone Number or Email](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/reference/contact-v3/user/batch_get_id) | Obtain user ID via email or mobile number (contact:user.id:readonly) |
### How to enable a specified OpenAPI?
To enable specific OpenAPI tools, you can specify them in the MCP configuration file using the `-t` parameter. Instructions for using this parameter:
* Refer to [tools](https://github.com/larksuite/lark-openapi-mcp/tree/main/docs) to pass the corresponding **MCP tool names** for the tools.
* You can pass [preset tool sets](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/advanced-configuration#613c137b). For example, passing the message preset tool set (preset.im.default) will enable messaging APIs in bulk.
* Multiple parameter values are supported simultaneously (including individual API tools and preset tool set names), separated by commas.
* This method fully overrides the default enabled API tools, enabling only the API tools included in the `-t` parameter.
The example configuration is as follows:
`{ "mcpServers": { "lark-mcp": { "command": "npx", "args": [ "-y", "@larksuiteoapi/lark-mcp", "mcp", "-a", "", "-s", "", "-t", "im.v1.message.create,im.v1.message.list,im.v1.chat.create" ] } }}`
### Does user authentication support automatic refresh upon expiration?
Yes. After completing user authentication using the OpenAPI MCP **login** command parameters, the system will check whether the user_access_token has expired before making API requests. If it has expired, the user_access_token will be refreshed automatically.
If the automatic refresh fails, the agent will push a notification prompting you to visit the authorization page and re-authorize as instructed.
Feedback
[Previous:(Recommended) Call Lark MCP Server in Remote Mode (Beta)](https://open.larksuite.com/document/mcp_open_tools/call-feishu-mcp-server-in-remote-mode)[Next:Advanced configuration](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/advanced-configuration)
Need help with a problem?
Submit feedback
Please log in first before exploring any API.
Log In
RUN[Go to API Explorer](https://open.larksuite.com/api-explorer?from=op_doc&)
Need help with a problem?
Submit feedback
The contents of this article
[Usage restrictions](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#ce3946c1 "Usage restrictions")
[Preparations](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#75fc772b "Preparations")
[Creating a Lark app](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#73418458 "Creating a Lark app")
[Install Node.js](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#64a62e2b "Install Node.js")
[Install OpenAPI MCP](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#1bb5cad4 "Install OpenAPI MCP")
[Use OpenAPI MCP](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#d1a17bd0 "Use OpenAPI MCP")
[FAQ](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#c12d6bc5 "FAQ")
[Which OpenAPIs are enabled by default in the MCP tool?](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#6f8952d9 "Which OpenAPIs are enabled by default in the MCP tool?")
[How to enable a specified OpenAPI?](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#1a7204ad "How to enable a specified OpenAPI?")
[Does user authentication support automatic refresh upon expiration?](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation#513687f0 "Does user authentication support automatic refresh upon expiration?")