"""
OAuth Callback API Routes
Handles Lark OAuth authorization callbacks
"""
import logging
import secrets
from typing import Dict, Any
from fastapi import APIRouter, Query, HTTPException
from fastapi.responses import HTMLResponse

from app.services.lark_auth import lark_auth_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/oauth", tags=["oauth"])


@router.get("/authorize")
async def authorize_redirect(
    user_id: str = Query(..., description="Lark user ID to authorize"),
    chat_id: str = Query(..., description="Chat ID for context")
):
    """
    Redirect endpoint to initiate OAuth flow
    
    This endpoint is called when user needs to authorize.
    It generates a state token and redirects to Lark's OAuth page.
    """
    # Generate state for CSRF protection
    state = secrets.token_urlsafe(32)
    
    # TODO: Store state with user_id and chat_id in database/cache
    # For now, we'll encode it in the state parameter
    state_data = f"{user_id}:{chat_id}:{state}"
    
    # Build authorization URL
    auth_url = lark_auth_service.build_authorization_url(state_data)
    
    logger.info(f"Redirecting user {user_id} to OAuth authorization")
    
    # Return HTML with auto-redirect
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Project Clover - Authorization</title>
        <meta charset="utf-8">
        <meta http-equiv="refresh" content="0;url={auth_url}">
        <style>
            body {{
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
                display: flex;
                justify-content: center;
                align-items: center;
                height: 100vh;
                margin: 0;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            }}
            .container {{
                text-align: center;
                background: white;
                padding: 40px;
                border-radius: 10px;
                box-shadow: 0 10px 40px rgba(0,0,0,0.2);
            }}
            h1 {{
                color: #333;
                margin-bottom: 20px;
            }}
            p {{
                color: #666;
                margin-bottom: 30px;
            }}
            .btn {{
                display: inline-block;
                padding: 12px 30px;
                background: #667eea;
                color: white;
                text-decoration: none;
                border-radius: 5px;
                font-weight: 500;
                transition: background 0.3s;
            }}
            .btn:hover {{
                background: #5568d3;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🔐 Project Clover Authorization</h1>
            <p>Redirecting you to Lark for authorization...</p>
            <p>If you are not redirected automatically, please click the button below:</p>
            <a href="{auth_url}" class="btn">Authorize Now</a>
        </div>
    </body>
    </html>
    """
    
    return HTMLResponse(content=html_content)


@router.get("/callback")
async def oauth_callback(
    code: str = Query(..., description="Authorization code from Lark"),
    state: str = Query(..., description="State parameter for CSRF protection")
):
    """
    OAuth callback endpoint
    
    This is called by Lark after user authorizes the app.
    Exchanges the authorization code for access token and stores user session.
    """
    try:
        # Parse state data
        try:
            user_id, chat_id, state_token = state.split(":", 2)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid state parameter")
        
        # TODO: Validate state token from database/cache
        
        logger.info(f"OAuth callback for user {user_id}")
        
        # Exchange code for tokens
        token_response = await lark_auth_service.exchange_code_for_token(code)
        
        logger.info(f"Token response: {token_response}")
        
        access_token = token_response.get("access_token")
        refresh_token = token_response.get("refresh_token")
        expires_in = token_response.get("expires_in", 7200)
        
        if not access_token:
            raise HTTPException(status_code=500, detail="No access token returned")
        
        # Get user information
        user_info = await lark_auth_service.get_user_info(access_token)
        
        # Log the user info we received for debugging
        logger.info(f"Received user info from Lark API: {user_info}")
        logger.info(f"User info keys: {list(user_info.keys()) if user_info else 'None'}")
        
        # Store user session
        await lark_auth_service.store_user_session(
            user_id=user_id,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=expires_in,
            user_info=user_info
        )
        
        logger.info(f"Successfully authorized user {user_id}")
        
        # Send success message back to Lark chat
        await send_authorization_success_message(user_id, chat_id, user_info)
        
        # Return success page
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Authorization Successful</title>
            <meta charset="utf-8">
            <style>
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    height: 100vh;
                    margin: 0;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                }}
                .container {{
                    text-align: center;
                    background: white;
                    padding: 40px;
                    border-radius: 10px;
                    box-shadow: 0 10px 40px rgba(0,0,0,0.2);
                    max-width: 500px;
                }}
                .success-icon {{
                    font-size: 60px;
                    margin-bottom: 20px;
                }}
                h1 {{
                    color: #333;
                    margin-bottom: 15px;
                }}
                p {{
                    color: #666;
                    line-height: 1.6;
                    margin-bottom: 20px;
                }}
                .user-info {{
                    background: #f7f7f7;
                    padding: 15px;
                    border-radius: 5px;
                    margin: 20px 0;
                }}
                .user-info strong {{
                    color: #667eea;
                }}
                .close-btn {{
                    display: inline-block;
                    padding: 12px 30px;
                    background: #28a745;
                    color: white;
                    text-decoration: none;
                    border-radius: 5px;
                    font-weight: 500;
                    border: none;
                    cursor: pointer;
                    transition: background 0.3s;
                }}
                .close-btn:hover {{
                    background: #218838;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="success-icon">✅</div>
                <h1>Authorization Successful!</h1>
                <div class="user-info">
                    <strong>Logged in as:</strong> {user_info.get('name', 'User')}
                </div>
                <p>You have successfully authorized Project Clover.</p>
                <p>You can now close this page and return to Lark to start using the bot!</p>
                <button class="close-btn" onclick="window.close()">Close This Page</button>
            </div>
            <script>
                // Auto-close after 5 seconds
                setTimeout(function() {{
                    window.close();
                }}, 5000);
            </script>
        </body>
        </html>
        """
        
        return HTMLResponse(content=html_content)
    
    except Exception as e:
        logger.error(f"OAuth callback error: {e}", exc_info=True)
        
        # Return error page
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Authorization Failed</title>
            <meta charset="utf-8">
            <style>
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    height: 100vh;
                    margin: 0;
                    background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
                }}
                .container {{
                    text-align: center;
                    background: white;
                    padding: 40px;
                    border-radius: 10px;
                    box-shadow: 0 10px 40px rgba(0,0,0,0.2);
                    max-width: 500px;
                }}
                .error-icon {{
                    font-size: 60px;
                    margin-bottom: 20px;
                }}
                h1 {{
                    color: #dc3545;
                    margin-bottom: 15px;
                }}
                p {{
                    color: #666;
                    line-height: 1.6;
                }}
                .error-details {{
                    background: #f8d7da;
                    color: #721c24;
                    padding: 15px;
                    border-radius: 5px;
                    margin: 20px 0;
                    font-size: 14px;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="error-icon">❌</div>
                <h1>Authorization Failed</h1>
                <p>We encountered an error while trying to authorize your account.</p>
                <div class="error-details">
                    {str(e)}
                </div>
                <p>Please try again or contact support if the problem persists.</p>
            </div>
        </body>
        </html>
        """
        
        return HTMLResponse(content=html_content, status_code=500)


async def send_authorization_success_message(user_id: str, chat_id: str, user_info: Dict[str, Any]):
    """
    Send success message and initial profiling card after authorization

    Args:
        user_id: Lark user ID
        chat_id: Chat ID to send message to
        user_info: User information from Lark
    """
    try:
        from app.services.lark_client import lark_client
        from app.services.lark_card_builder import build_success_card, build_user_profiling_welcome_card

        user_name = user_info.get("name", "User")

        # First, send success card
        success_card = build_success_card(user_name)
        await lark_client.send_card_message(
            receive_id=chat_id,
            card_content=success_card,
            receive_id_type="chat_id"
        )
        
        logger.info(f"Sent authorization success card to chat {chat_id}")
        
        # Wait a moment for better UX
        import asyncio
        await asyncio.sleep(1)
        
        # Then send the profiling welcome card
        profiling_card = build_user_profiling_welcome_card()
        await lark_client.send_card_message(
            receive_id=chat_id,
            card_content=profiling_card,
            receive_id_type="chat_id"
        )
        
        logger.info(f"Sent profiling welcome card to chat {chat_id}")

    except Exception as e:
        logger.error(f"Error sending success message: {e}")
