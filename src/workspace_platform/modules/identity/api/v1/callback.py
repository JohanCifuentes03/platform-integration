"""
OAuth Callback Handler

Handles Google OAuth callback and creates Account/Integration.
Added to Identity module API routes.
"""
from fastapi import APIRouter, Query, HTTPException, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import uuid4
from datetime import datetime, timedelta
import json
import base64
import os

from workspace_platform.shared.database import get_db
from workspace_platform.shared.services import get_logger
from workspace_platform.modules.identity.domain.services.oauth_service import OAuthService
from workspace_platform.modules.identity.infrastructure.database import (
    TenantRepository,
    AccountRepository,
    IntegrationRepository,
    Account,
    Integration,
)
from workspace_platform.modules.mcp.domain.registry import get_scopes_for_service

logger = get_logger(__name__)

router = APIRouter(prefix="/identity", tags=["identity"])


@router.get("/callback")
async def oauth_callback(
    code: str = Query(..., description="Authorization code"),
    state: str = Query(..., description="State (base64 encoded JSON)"),
    db: AsyncSession = Depends(get_db)
):
    """
    OAuth 2.1 callback endpoint.
    
    Exchanges code for credentials and creates Account/Integration.
    State format: base64({tenant_id, service, tools})
    """
    try:
        # Decode state (base64 JSON with tenant_id, service, tools)
        try:
            state_json = base64.urlsafe_b64decode(state.encode()).decode()
            state_data = json.loads(state_json)
            tenant_id = state_data["tenant_id"]
            service = state_data["service"]
            tools = state_data.get("tools", [])
        except Exception as e:
            logger.error(f"Failed to decode state: {e}")
            raise HTTPException(status_code=400, detail="Invalid state parameter")
        
        logger.info(f"OAuth callback for tenant={tenant_id}, service={service}, tools={len(tools)}")
        
        # Exchange code for credentials
        oauth_service = OAuthService()
        scopes = get_scopes_for_service(service)
        credentials = oauth_service.exchange_code_for_credentials(code, scopes=scopes)
        
        # Get user info
        from googleapiclient.discovery import build
        userinfo_service = build('oauth2', 'v2', credentials=credentials)
        user_info = userinfo_service.userinfo().get().execute()
        user_email = user_info.get('email')
        
        if not user_email:
            raise HTTPException(status_code=400, detail="Could not get user email")
        
        logger.info(f"User authenticated: {user_email}")
        
        # Get tenant
        tenant_repo = TenantRepository(db)
        tenant = await tenant_repo.get_by_name(tenant_id)
        if not tenant:
            raise HTTPException(status_code=404, detail=f"Tenant {tenant_id} not found")
        
        # Get or create Account
        account_repo = AccountRepository(db)
        account = await account_repo.get_by_email(str(tenant.id), user_email)
        
        if not account:
            account = Account(
                id=uuid4(),
                tenant_id=tenant.id,
                email=user_email,
                created_at=datetime.utcnow()
            )
            account = await account_repo.create(account)
            logger.info(f"Created new account: {account.id}")
        else:
            logger.info(f"Found existing account: {account.id}")
        
        # Check if integration for this service already exists
        integration_repo = IntegrationRepository(db)
        existing_integration = await integration_repo.get_by_account_and_service(str(account.id), service)
        
        if existing_integration:
            # Update tokens on existing integration
            await integration_repo.update_tokens(
                str(existing_integration.id),
                credentials.token,
                credentials.refresh_token,
                credentials.expiry
            )
            integration = existing_integration
            logger.info(f"Updated existing integration: {integration.id}")
        else:
            # Create new integration
            external_url = os.getenv("WORKSPACE_EXTERNAL_URL", "http://localhost:8000")
            mcp_token = str(uuid4())
            
            integration = Integration(
                id=uuid4(),
                account_id=account.id,
                service=service,
                mcp_token=mcp_token,
                access_token=credentials.token,
                refresh_token=credentials.refresh_token,
                token_expiry=credentials.expiry,
                tools=tools,
                created_at=datetime.utcnow(),
                expires_at=datetime.utcnow() + timedelta(days=365),
                is_active=True
            )
            integration = await integration_repo.create(integration)
            logger.info(f"Created new integration: {integration.id}")
        
        # Build MCP URL
        external_url = os.getenv("WORKSPACE_EXTERNAL_URL", "http://localhost:8000")
        mcp_url = f"{external_url}/mcp?token={integration.mcp_token}"
        
        # Return success page with postMessage
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Autenticación exitosa</title>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <style>
                * {{
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                }}
                
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    min-height: 100vh;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    padding: 20px;
                }}
                
                .container {{
                    text-align: center;
                    background: white;
                    padding: 3rem 2rem;
                    border-radius: 16px;
                    box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                    max-width: 400px;
                    width: 100%;
                    animation: slideIn 0.3s ease-out;
                }}
                
                @keyframes slideIn {{
                    from {{
                        opacity: 0;
                        transform: translateY(-20px);
                    }}
                    to {{
                        opacity: 1;
                        transform: translateY(0);
                    }}
                }}
                
                .success-icon {{
                    width: 80px;
                    height: 80px;
                    margin: 0 auto 1.5rem;
                    background: linear-gradient(135deg, #10b981 0%, #059669 100%);
                    border-radius: 50%;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    font-size: 48px;
                    color: white;
                    animation: scaleIn 0.5s ease-out 0.2s both;
                }}
                
                @keyframes scaleIn {{
                    from {{
                        transform: scale(0);
                    }}
                    to {{
                        transform: scale(1);
                    }}
                }}
                
                h1 {{
                    color: #1f2937;
                    font-size: 24px;
                    margin-bottom: 0.5rem;
                    font-weight: 600;
                }}
                
                .email {{
                    color: #6b7280;
                    font-size: 16px;
                    margin: 1rem 0;
                    padding: 0.75rem 1rem;
                    background: #f3f4f6;
                    border-radius: 8px;
                    font-weight: 500;
                }}
                
                .message {{
                    color: #9ca3af;
                    font-size: 14px;
                    margin-top: 1.5rem;
                }}
                
                .spinner {{
                    display: inline-block;
                    width: 16px;
                    height: 16px;
                    border: 2px solid #e5e7eb;
                    border-top-color: #667eea;
                    border-radius: 50%;
                    animation: spin 0.8s linear infinite;
                    margin-left: 8px;
                    vertical-align: middle;
                }}
                
                @keyframes spin {{
                    to {{ transform: rotate(360deg); }}
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="success-icon">✓</div>
                <h1>¡Autenticación exitosa!</h1>
                <div class="email">{user_email}</div>
                <p class="message">
                    Cerrando ventana<span class="spinner"></span>
                </p>
            </div>
            
            <script>
                // Send data to parent window using postMessage
                if (window.opener) {{
                    window.opener.postMessage(
                        {{
                            status: 'success',
                            integration_id: '{integration.id}',
                            account_id: '{account.id}',
                            service: '{service}',
                            mcp_token: '{integration.mcp_token}',
                            mcp_url: '{mcp_url}',
                            user_email: '{user_email}',
                            tenant_id: '{tenant_id}'
                        }},
                        '*' // In production, specify exact origin
                    );
                    
                    // Close popup after sending message
                    setTimeout(() => {{
                        window.close();
                    }}, 2000);
                }} else {{
                    console.error('window.opener not found - popup might have been opened incorrectly');
                    document.querySelector('.message').innerHTML = 
                        'Error: No se pudo comunicar con la ventana principal. Por favor, cierra esta ventana manualmente.';
                }}
            </script>
        </body>
        </html>
        """
        
        return HTMLResponse(content=html_content)
        
    except Exception as e:
        logger.error(f"OAuth callback error: {e}", exc_info=True)
        
        # Escape error message for JavaScript
        error_msg = str(e).replace("'", "\\'").replace('"', '\\"')
        error_display = str(e)
        
        # Return error page with postMessage
        error_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Error de autenticación</title>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <style>
                * {{
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                }}
                
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    min-height: 100vh;
                    background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
                    padding: 20px;
                }}
                
                .container {{
                    text-align: center;
                    background: white;
                    padding: 3rem 2rem;
                    border-radius: 16px;
                    box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                    max-width: 400px;
                    width: 100%;
                }}
                
                .error-icon {{
                    width: 80px;
                    height: 80px;
                    margin: 0 auto 1.5rem;
                    background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
                    border-radius: 50%;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    font-size: 48px;
                    color: white;
                }}
                
                h1 {{
                    color: #1f2937;
                    font-size: 24px;
                    margin-bottom: 1rem;
                    font-weight: 600;
                }}
                
                .error-message {{
                    color: #6b7280;
                    font-size: 14px;
                    margin: 1rem 0;
                    padding: 1rem;
                    background: #fef2f2;
                    border-radius: 8px;
                    border-left: 4px solid #ef4444;
                    text-align: left;
                }}
                
                .message {{
                    color: #9ca3af;
                    font-size: 14px;
                    margin-top: 1.5rem;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="error-icon">✕</div>
                <h1>Error de autenticación</h1>
                <div class="error-message">{error_display}</div>
                <p class="message">Esta ventana se cerrará automáticamente...</p>
            </div>
            
            <script>
                // Send error to parent window using postMessage
                if (window.opener) {{
                    window.opener.postMessage(
                        {{
                            status: 'error',
                            error: '{error_msg}'
                        }},
                        '*'
                    );
                    
                    setTimeout(() => {{
                        window.close();
                    }}, 3000);
                }} else {{
                    console.error('window.opener not found');
                }}
            </script>
        </body>
        </html>
        """
        
        return HTMLResponse(content=error_html, status_code=500)

