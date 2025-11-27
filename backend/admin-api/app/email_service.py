"""
Email service for sending invitation and notification emails
"""
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType
from pydantic import EmailStr
from typing import List, Optional
import logging
import os
from pathlib import Path

from app.config import settings

logger = logging.getLogger(__name__)


# Email configuration
def get_mail_config() -> Optional[ConnectionConfig]:
    """
    Get email configuration from settings.
    Returns None if email is not configured.
    """
    if not settings.MAIL_SERVER or not settings.MAIL_FROM:
        logger.warning("Email service not configured - MAIL_SERVER or MAIL_FROM missing")
        return None
    
    # Ensure template folder exists
    template_folder = Path(__file__).parent / "email_templates"
    template_folder.mkdir(exist_ok=True)

    return ConnectionConfig(
        MAIL_USERNAME=settings.MAIL_USERNAME or "",
        MAIL_PASSWORD=settings.MAIL_PASSWORD or "",
        MAIL_FROM=settings.MAIL_FROM,
        MAIL_PORT=settings.MAIL_PORT,
        MAIL_SERVER=settings.MAIL_SERVER,
        MAIL_FROM_NAME=settings.MAIL_FROM_NAME,
        MAIL_STARTTLS=settings.MAIL_STARTTLS,
        MAIL_SSL_TLS=settings.MAIL_SSL_TLS,
        USE_CREDENTIALS=settings.MAIL_USE_CREDENTIALS,
        VALIDATE_CERTS=settings.MAIL_VALIDATE_CERTS,
        TEMPLATE_FOLDER=str(template_folder)
    )


async def send_invitation_email(
    to_email: EmailStr,
    invitee_name: str,
    inviter_name: str,
    solution_type: str,
    invitation_token: str,
    expires_at,
    user_role: str,
    temp_password: Optional[str] = None,
    sender_email: Optional[str] = None
) -> bool:
    """
    Send invitation email to a new user.

    Two types of invitations:
    1. Admin users: Receive frontend URL + temporary password
    2. Regular users (FC/Developer): Receive Lark bot installation instructions

    Args:
        to_email: Email address of the recipient
        invitee_name: Name of the recipient
        inviter_name: Name of the admin sending the invitation
        solution_type: Solution type (SAP B1, PN Lotus, PN V12, PN V10)
        invitation_token: Unique invitation token
        expires_at: Expiration datetime
        user_role: User role ('admin', 'fc', or 'developer')
        temp_password: Temporary password (required for admin users)
        sender_email: Email of the admin sending the invitation (optional)

    Returns:
        True if email sent successfully, False otherwise
    """
    recipient_email = to_email
    recipient_name = invitee_name
    is_admin = user_role == "admin"
    mail_config = get_mail_config()

    if not mail_config:
        logger.error("Cannot send invitation email - email service not configured")
        return False

    # Use sender's email and name for personalization
    from_email = sender_email or settings.MAIL_FROM
    from_name = inviter_name or settings.MAIL_FROM_NAME

    # Calculate expiry hours
    from datetime import datetime
    expiry_hours = int((expires_at - datetime.utcnow()).total_seconds() / 3600)

    # Email body (HTML) - Different for admin vs regular users
    sender_display = f"{inviter_name} ({sender_email})" if sender_email else inviter_name

    if is_admin:
        # Admin invitation with frontend URL and temporary password
        invitation_link = f"{settings.FRONTEND_URL}/accept-invitation?token={invitation_token}"
        credentials_section = f"""
            <div class="credentials">
                <p><strong>Your Login Credentials:</strong></p>
                <p><strong>Email:</strong> {recipient_email}</p>
                <p><strong>Temporary Password:</strong> <code>{temp_password}</code></p>
                <p><strong>Solution Access:</strong> {solution_type}</p>
            </div>
        """
        action_text = "Please click the button below to accept your invitation and set up your admin account:"
        action_button = f'<a href="{invitation_link}" class="button">Accept Invitation & Access Admin Console</a>'
        important_note = "<p><strong>Important:</strong> You will be required to change your password upon your first login for security purposes.</p>"
    else:
        # Regular user invitation with Lark bot installation
        lark_bot_url = getattr(settings, 'LARK_BOT_URL', 'https://applink.feishu.cn/client/chat/open?openId=YOUR_BOT_ID')
        credentials_section = f"""
            <div class="credentials">
                <p><strong>Your Access Details:</strong></p>
                <p><strong>Email:</strong> {recipient_email}</p>
                <p><strong>Solution Access:</strong> {solution_type}</p>
                <p><strong>Role:</strong> {user_role.upper()}</p>
            </div>
        """
        action_text = "To get started with Project Clover, please install our Lark Bot by clicking the button below:"
        action_button = f'<a href="{lark_bot_url}" class="button">Install Clover Bot on Lark</a>'
        important_note = """
        <p><strong>Getting Started:</strong></p>
        <ol style="margin-left: 20px; margin-top: 10px;">
            <li>Click the button above to open the Clover Bot in Lark</li>
            <li>Send a message to the bot to activate your account</li>
            <li>The bot will guide you through the setup process</li>
        </ol>
        <p style="margin-top: 15px;"><strong>Note:</strong> Your invitation token will be automatically validated when you first interact with the bot.</p>
        """

    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        body {{
            font-family: Quicksand, Arial, sans-serif;
            line-height: 1.6;
            color: #111613; /* Resolute Black */
            max-width: 600px;
            margin: 0 auto;
            padding: 20px;
            background-color: #F9F9F9; /* Infinite White */
        }}

        .header {{
            background-color: #F9F9F9;
            color: #111613;
            text-align: center;
            padding: 24px 20px;
            border-radius: 10px 10px 0 0;
            border-bottom: 1px solid #E5E7EB;
            font-family: Panton, Arial, sans-serif;
        }}

        h1 {{
            margin: 0;
            font-size: 26px;
            font-weight: bold;
        }}

        .content {{
            background-color: #FFFFFF;
            padding: 30px;
            border-radius: 0 0 10px 10px;
            border: 1px solid #E5E7EB;
        }}

        .button {{
            display: inline-block;
            background-color: #37A533; /* Progressive Green */
            color: white !important;
            padding: 12px 32px;
            text-decoration: none;
            border-radius: 6px;
            font-weight: bold;
            font-family: Panton, Arial, sans-serif;
        }}

        .button:hover {{
            background-color: #1E651C; /* Vanguard Green */
        }}

        .credentials {{
            background-color: #F9F9F9; /* Infinite White surface */
            border-left: 4px solid #37A533; /* Progressive Green */
            padding: 15px;
            margin: 25px 0;
            border-radius: 6px;
        }}

        .warning {{
            color: #B45309;
            font-weight: bold;
        }}

        .sender-info {{
            background-color: #F9F9F9;
            border: 1px solid #E5E7EB;
            border-radius: 6px;
            padding: 12px;
            margin-top: 20px;
            font-size: 14px;
        }}

        .footer {{
            text-align: center;
            color: #6B7280;
            font-size: 12px;
            margin-top: 35px;
        }}

        .footer-logo {{
            margin-top: 15px;
        }}
    </style>
    </head>

    <body>
        <div class="header">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="text-align: center; margin: auto;">
            <tr>
                <td align="center" style="padding-bottom: 6px;">
                    <table role="presentation" cellspacing="0" cellpadding="0" style="margin: auto;">
                        <tr>
                            <!-- Logo -->
                            <td style="vertical-align: middle; padding-right: 12px;">
                                <img src="cid:clover_logo" alt="Project Clover" width="70" style="display: block;"/>
                            </td>

                            <!-- Title -->
                            <td style="vertical-align: middle; text-align: left;">
                                <h1 style="margin: 0; font-size: 26px; font-family: Panton, Arial, sans-serif;">
                                    Project Clover
                                </h1>
                                <p style="margin: 4px 0 0; font-size: 14px;">
                                    Admin Console Invitation
                                </p>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </div>


        <div class="content">
            <p>Hello {recipient_name or 'there'},</p>

            <p>You have been invited by <strong>{sender_display}</strong> to access
            <strong>Project Clover</strong> for <strong>{solution_type}</strong> solution.</p>

            {credentials_section}

            <p class="warning">⚠️ This invitation expires in {expiry_hours} hours.</p>

            <p>{action_text}</p>

            <center>
                {action_button}
            </center>

            {important_note}

            <p>If you did not expect this invitation, you may safely ignore this message or contact your system administrator.</p>

            <div class="sender-info">
                <strong>Invited by:</strong> {sender_display}
            </div>
        </div>

        <div class="footer">
            <p>This is an automated email from Project Clover Admin Console.</p>
            <p>© 2025 Project Clover. All rights reserved.</p>

            <div class="footer-logo">
                <img src="cid:direc_logo" alt="Direc Logo" width="120"/>
            </div>
        </div>
    </body>
    </html>
    """

    # Prepare attachments with CID
    clover_logo_path = Path(__file__).parent / "assets" / "clover-icon-nobg.png"
    direc_logo_path = Path(__file__).parent / "assets" / "direc-logo.png"
    
    attachments = []
    
    # Add clover logo if exists
    if clover_logo_path.exists():
        attachments.append({
            "file": str(clover_logo_path),
            "headers": {
                "Content-ID": "<clover_logo>",
                "Content-Disposition": "inline"
            }
        })
    
    # Add direc logo if exists
    if direc_logo_path.exists():
        attachments.append({
            "file": str(direc_logo_path),
            "headers": {
                "Content-ID": "<direc_logo>",
                "Content-Disposition": "inline"
            }
        })

    try:
        message = MessageSchema(
            subject=f"Invitation to Project Clover Admin Console",
            recipients=[recipient_email],
            body=html_body,
            subtype=MessageType.html,
            from_email=from_email,
            from_name=from_name,
            reply_to=[sender_email] if sender_email else [],
            attachments=attachments
        )

        fm = FastMail(mail_config)
        await fm.send_message(message)

        logger.info(f"Invitation email sent successfully to {recipient_email} from {from_email}")
        return True

    except Exception as e:
        logger.error(f"Failed to send invitation email to {recipient_email}: {str(e)}")
        return False


async def send_password_reset_email(
    recipient_email: EmailStr,
    recipient_name: Optional[str],
    reset_token: str
) -> bool:
    """
    Send password reset email.

    Args:
        recipient_email: Email address of the recipient
        recipient_name: Name of the recipient (optional)
        reset_token: Password reset token

    Returns:
        True if email sent successfully, False otherwise
    """
    mail_config = get_mail_config()

    if not mail_config:
        logger.error("Cannot send password reset email - email service not configured")
        return False

    # Create reset link
    reset_link = f"{settings.FRONTEND_URL}/reset-password?token={reset_token}"

    # Email body (HTML)
    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{
                font-family: Arial, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
            }}
            .header {{
                background-color: #4F46E5;
                color: white;
                padding: 20px;
                text-align: center;
                border-radius: 8px 8px 0 0;
            }}
            .content {{
                background-color: #f9fafb;
                padding: 30px;
                border-radius: 0 0 8px 8px;
            }}
            .button {{
                display: inline-block;
                background-color: #4F46E5;
                color: white;
                padding: 12px 30px;
                text-decoration: none;
                border-radius: 6px;
                margin: 20px 0;
            }}
            .warning {{
                color: #dc2626;
                font-weight: bold;
            }}
            .footer {{
                text-align: center;
                color: #6b7280;
                font-size: 12px;
                margin-top: 30px;
            }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>Project Clover</h1>
            <p>Password Reset Request</p>
        </div>
        <div class="content">
            <p>Hello {recipient_name or 'there'},</p>

            <p>We received a request to reset your password for your Project Clover Admin Console account.</p>

            <p class="warning">⚠️ This reset link expires in {settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES} minutes.</p>

            <p>Click the button below to reset your password:</p>

            <center>
                <a href="{reset_link}" class="button">Reset Password</a>
            </center>

            <p style="font-size: 12px; color: #6b7280;">
                Or copy this link to your browser:<br>
                <a href="{reset_link}">{reset_link}</a>
            </p>

            <p>If you did not request a password reset, please ignore this email. Your password will remain unchanged.</p>
        </div>
        <div class="footer">
            <p>This is an automated email from Project Clover Admin Console.</p>
            <p>© 2025 Project Clover. All rights reserved.</p>
        </div>
    </body>
    </html>
    """

    # Plain text version
    text_body = f"""
    Project Clover - Password Reset Request

    Hello {recipient_name or 'there'},

    We received a request to reset your password for your Project Clover Admin Console account.

    ⚠️ This reset link expires in {settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES} minutes.

    Please visit the following link to reset your password:
    {reset_link}

    If you did not request a password reset, please ignore this email. Your password will remain unchanged.

    ---
    This is an automated email from Project Clover Admin Console.
    © 2025 Project Clover. All rights reserved.
    """

    try:
        message = MessageSchema(
            subject="Password Reset Request - Project Clover",
            recipients=[recipient_email],
            body=html_body,
            subtype=MessageType.html
        )

        fm = FastMail(mail_config)
        await fm.send_message(message)

        logger.info(f"Password reset email sent successfully to {recipient_email}")
        return True

    except Exception as e:
        logger.error(f"Failed to send password reset email to {recipient_email}: {str(e)}")
        return False
