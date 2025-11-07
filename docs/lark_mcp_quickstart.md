Develop agent based on OpenAPI MCP - MCP - Documentation - Lark Developer
===============
[![Image 1: lark](https://lf-package-sg.larksuitecdn.com/obj/lark-static-sgsaas/lark/open/doc/frontend/images/09315cac72a0d8cc9d600f399b22aa48.svg)](https://open.larksuite.com/?lang=en-US)
* [Customer Stories](https://open.larksuite.com/solutions?lang=en-US)
* [Documentation](https://open.larksuite.com/document)
* [Changelog](https://open.larksuite.com/changelog)
* [App Directory](https://app.larksuite.com/?lang=en-US)
* [Developer Console](https://open.larksuite.com/app?lang=en-US)
Login
* [Home](https://open.larksuite.com/document/home/index)
* [Developer Guides](https://open.larksuite.com/document/home/intro)
* [Server API](https://open.larksuite.com/document/ukTMukTMukTM/uITNz4iM1MjLyUzM)
* [Client API](https://open.larksuite.com/document/uYjL24iN/uMTMuMTMuMTM/)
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
Develop agent based on OpenAPI MCP
Develop agent based on OpenAPI MCP
==================================
Copy Page
Last updated on 2025-08-05
The contents of this article
[Code sample](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/quick-start-guides/quick-integration-with-openapi-mcp#1a8dee46 "Code sample")
[Effect](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/quick-start-guides/quick-integration-with-openapi-mcp#6ebc2674 "Effect")
[Preparations](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/quick-start-guides/quick-integration-with-openapi-mcp#75fc772b "Preparations")
[Step 1: Create and publish an app](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/quick-start-guides/quick-integration-with-openapi-mcp#5be46c0c "Step 1: Create and publish an app")
[Step 2: Download code sample and configure the .env file](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/quick-start-guides/quick-integration-with-openapi-mcp#49b2a587 "Step 2: Download code sample and configure the .env file")
[Step 3: Start and run the project](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/quick-start-guides/quick-integration-with-openapi-mcp#5df52a2e "Step 3: Start and run the project")
[Step 4: Customize prompts](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/quick-start-guides/quick-integration-with-openapi-mcp#227a380d "Step 4: Customize prompts")
[FAQs](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/quick-start-guides/quick-integration-with-openapi-mcp#2d7f6d58 "FAQs")
Develop Agent based on OpenAPI MCP
==================================
This article helps you quickly develop intelligent agents integrated with the OpenAPI MCP protocol using Go, Python, Java, and Node.js, enabling efficient construction and invocation in a multi-language environment.
Code sample
-----------
You can visit [GitHub](https://github.com/larksuite/lark-samples/tree/main/mcp_quick_demo) to get the project.
Effect
------
The following example demonstrates the effect of accessing MCP after running the project, using claude-3.7-sonnet and Go language as an example. The default query in the code is as follows. MCP will call the `docx.v1.document.rawContent` API to retrieve and return the document content:
`Please read the Lark document of https://feishu.feishu.cn/docx/WtwHdAngzoEU9IxyfhtcYsHCnDe by tenant_access_token`
![Image 2](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/1dd8ae7473572b18161a23a99e171043_3IgCJtD4AV.png?height=1430&lazyload=true&maxWidth=550&width=2888)
Preparations
------------
Before starting the steps in this tutorial, you need to complete the following preparations:
* Have access to the OpenAI API for the AI model, used to configure the `OPENAI_API_KEY`, `OPENAI_MODEL`, and `OPENAI_BASE_URL` parameters. This tutorial uses claude-3.7-sonnet as an example. For information on how to obtain the parameters, refer to [Compatible OpenAI API](https://docs.byteplus.com/en/docs/ModelArk/1330626).
* Ensure that you have installed [Node.js](https://nodejs.org/) and that the Node version is higher than V20.0.0.
Step 1: Create and publish an app
---------------------------------
This step introduces how to create an app and configure specified capabilities and permissions for the app. It is recommended that you [create a new enterprise](https://www.feishu.cn/hc/zh-CN/articles/360043741453-%E5%88%9B%E5%BB%BA%E4%BC%81%E4%B8%9A), create an app in the new enterprise, and add permissions to achieve permission-free review.
1. Log in to the Lark [Developer console](https://open.larksuite.com/app).
2. Click to create a **Custom App**, fill in the **name** and **description** of the app, and click **Create**.
3. Refer to the table below to configure the app.
| Configuration Item | Steps | Illustration |
| --- | --- | --- |
| Add App Capability: Bot | On the **App Capabilities > Add App Capability** page, add the **Bot** capability. | ![Image 3: image.png](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/9dee9583d7a19e51503937c69cee7d2d_ocD5byyxP4.png?height=906&lazyload=true&width=2836) |
| Apply for App Identity and User Identity Permissions | The API tools enabled by default in the OpenAPI MCP tool require the app to enable the following permissions. You need to paste the following content in the **Enable Permissions** interface to batch enable permissions (note to enable permissions for both app identity and user identity as needed). `im:chat:create, im:chat, im:message, wiki:wiki, wiki:wiki:readonly, docx:document, bitable:app, drive:drive, docs:document:import, contact:user.id:readonly` | ![Image 4: image.png](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/48ddfd385bcf770c825965764a5150ec_AeNhRs69Jb.png?height=1572&lazyload=true&width=2942) |
1. Publish the app to make the configurations take effect. You can also [create a new enterprise](https://www.feishu.cn/hc/zh-CN/articles/360043741453-%E5%88%9B%E5%BB%BA%E4%BC%81%E4%B8%9A), create an app in the new enterprise, and add permissions to achieve permission-free review.
Step 2: Download code sample and configure the .env file
--------------------------------------------------------
1. Use the Git command to clone the GitHub project:
`git clone https://github.com/larksuite/lark-samplescd mcp_quick_demo`
The MCP Quick Demo is implemented in Go, Python, Java, and Node.js. You can choose the language and framework that suits your needs.
2. In the selected code language folder, create a file named `.env` and paste the following environment variables. You can also directly modify and rename the existing `.env.example` file to `.env`. The configuration example is as follows:
`# App Configuration ExampleAPP_ID=cli_a8f75e4d91****** # The App ID of the app you createdAPP_SECRET=RekOQ8EV14shNMtZokRAmdmlab****** # The App Secret of the app you createdLARK_DOMAIN=https://open.larksuite.com # Lark domain, keep unchanged# Choose one of the following OpenAI API configurations# Remote Ark Configuration ExampleOPENAI_API_KEY=jgzRNvqN526pkr5IlZ3iXLTs********_GPT_AK OPENAI_MODEL=gcp-claude37-sonnet OPENAI_BASE_URL=https://search-va.byteintl.net/gpt/openapi/online/v2/crawl/openai/deployments# Local Ollama Configuration ExampleOPENAI_API_KEY=your_openai_api_key # Ollama does not validate hereOPENAI_MODEL=qwen2:7bOPENAI_BASE_URL=http://localhost:11434/v1`
Step 3: Start and run the project
---------------------------------
You can choose different languages to run the project as needed.
#### **Run the project in Go**
Before running the project in Go, ensure that the Go version is 1.24.1 or higher. Download it from [Go download and install](https://go.dev/doc/install). Below are the steps to run the project.
1. Navigate to the `go` folder and install dependencies:
`cd mcp_quick_demo/gogo mod tidy`
2. Start the service and view the running effect:
`go run .`
A successful run example is shown below:
![Image 5](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/0ef3730064442e31cadb749d4aeb3fb8_IfOB20q5vn.png?height=1426&lazyload=true&maxWidth=600&width=2882)
#### **Run the project in Java**
Before running the project in Java, ensure:
* Java version is 17 or higher
* Maven version is 3.6 or higher
Below are the steps to run the project.
1. Navigate to the `java` folder and build the project:
`cd mcp_quick_demo/javamvn clean compile`
2. Start the service and view the running effect:
`mvn spring-boot:run`
A successful run example is shown below:
![Image 6](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/43df1344a48efb93d0f39bbad841df6b_XDdAoRiIHF.png?height=870&lazyload=true&maxWidth=600&width=1799)
#### **Run the project in Node.js**
1. Navigate to the `node.js` folder and install dependencies:
`cd mcp_quick_demo/nodejsnpm install`
2. Start the service and view the running effect:
* **Method 1**: Use the AI SDK (`ai-sdk.js`) to integrate MCP:
`npm run dev:ai`
A successful run example is shown below:
![Image 7](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/180e6d3ead17f43afd52529bf1ddfb43_szLrI0aogB.png?height=861&lazyload=true&maxWidth=600&width=1159)
* **Method 2**: Use the LangChain (`langchain.js`) framework to integrate MCP:
`npm run dev:langchain`
A successful run example is shown below:
![Image 8](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/37ffa5713366dcca1add92ec07f337eb_asFgqwgdqR.png?height=864&lazyload=true&maxWidth=600&width=1796)
The information returned by calling the MCP tool and AI is shown below:
![Image 9](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/e63a3d7485c6165fb6cccc6481e1fb7d_GYEwXMTyT7.png?height=877&lazyload=true&maxWidth=600&width=1802)
#### **Run the project in Python**
Before running the project in Python, ensure the Python version is 3.13 or higher. Below are the steps to run the project.
1. Navigate to the `python` folder and set up the Python environment:
`cd mcp_quick_demo/pythonuv sync`
2. Start the service and view the running effect:
* **Method 1**: Use the `mcp-use.py` library to directly integrate MCP:
`uv run src/mcp-use.py`
A successful run example is shown below:
![Image 10](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/ed994515da922fb56f9bdbd38417cbb2_ZIajup99fM.png?height=865&lazyload=true&maxWidth=600&width=1800)
* **Method 2**: Use the LangChain (`langchain.js`) framework to integrate MCP:
`uv run src/langchain-demo.py`
A successful run example is shown below:
![Image 11](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/5350d0909165058f6905af4110d992ed_tuTKbofVDW.png?height=693&lazyload=true&maxWidth=600&width=1792)
Step 4: Customize prompts
-------------------------
In this demo, you can modify the prompts in the sample code to use the MCP tool for automating scenarios such as Lark Docs processing, conversation management, and calendar scheduling based on agents. Here, we demonstrate how to modify the prompt for user queries.
#### **Customize `Userprompt` in Go**
1. In the `go\prompt\prompt.go` file, customize `Userprompt` and run the project again. A customization example is shown below:
`Please create a base app`
The returned result is as follows:
![Image 12](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/f2d928543f31f1b8f0f4c64403cf6ee9_QMIji1u9tl.png?height=1134&lazyload=true&maxWidth=600&width=2876)
#### **Customize `ai.user.input` in Java**
1. In the `java\src\main\resources\application.properties` and `java\src\main\resources\application-windows.properties` files, customize `ai.user.input` and run the project again. A customization example is shown below:
`Please create a base app`
The returned result is as follows:
![Image 13](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/f37350d42234471812c617802357235f_vjvOtynOwk.png?height=657&lazyload=true&maxWidth=600&width=1563)
#### **Customize `Userprompt` in Node.js**
1. In the `nodejs\src\prompt.js` file, customize `userPrompt` and run the project again. A customization example is shown below:
`Please create a base app`
The returned result is as follows:
![Image 14](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/68bd19e951f0a9220a63f14dc04e5fce_cFhn9LoyzJ.png?height=719&lazyload=true&maxWidth=600&width=1788)
#### **Customize `user_prompt` in Python**
1. In the `python\src\prompt.py` file, customize `user_prompt` and run the project again. A customization example is shown below:
`Please create a base app`
The returned result is as follows:
![Image 15](https://sf16-sg.larksuitecdn.com/obj/open-platform-opendoc-sg/ab9a0545aa53dbfa97aa8d374b6c16c0_ku0YIQ0Wqv.png?height=874&lazyload=true&maxWidth=600&width=1796)
FAQs
----
Visit the [FAQs](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/use_cases) to learn about common issues and solutions when using OpenAPI MCP.
Feedback
[Previous:Develop OpenAPI MCP smart assistant](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/develop-mcp-intelligent-assistant-bot)[Next:(Recommended) Call Lark MCP Server in Remote Mode (Beta)](https://open.larksuite.com/document/mcp_open_tools/call-feishu-mcp-server-in-remote-mode)
Need help with a problem?
Submit feedback
Please log in first before exploring any API.
Log In
RUN[Go to API Explorer](https://open.larksuite.com/api-explorer?from=op_doc&)
Need help with a problem?
Submit feedback
The contents of this article
[Code sample](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/quick-start-guides/quick-integration-with-openapi-mcp#1a8dee46 "Code sample")
[Effect](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/quick-start-guides/quick-integration-with-openapi-mcp#6ebc2674 "Effect")
[Preparations](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/quick-start-guides/quick-integration-with-openapi-mcp#75fc772b "Preparations")
[Step 1: Create and publish an app](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/quick-start-guides/quick-integration-with-openapi-mcp#5be46c0c "Step 1: Create and publish an app")
[Step 2: Download code sample and configure the .env file](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/quick-start-guides/quick-integration-with-openapi-mcp#49b2a587 "Step 2: Download code sample and configure the .env file")
[Step 3: Start and run the project](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/quick-start-guides/quick-integration-with-openapi-mcp#5df52a2e "Step 3: Start and run the project")
[Step 4: Customize prompts](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/quick-start-guides/quick-integration-with-openapi-mcp#227a380d "Step 4: Customize prompts")
[FAQs](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/quick-start-guides/quick-integration-with-openapi-mcp#2d7f6d58 "FAQs")