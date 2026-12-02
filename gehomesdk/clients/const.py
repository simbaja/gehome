"""Constants"""

# OAuth2 credentials
OAUTH2_APP_ID = "com.ge.kitchen.wca.prd.android"
OAUTH2_CLIENT_ID = "564c31616c4f7474434b307435412b4d2f6e7672"
OAUTH2_CLIENT_SECRET = "6476512b5246446d452f697154444941387052645938466e5671746e5847593d"
OAUTH2_REDIRECT_URI = "brillion.4e617a766474657344444e562b5935566e51324a://oauth/redirect"

LOGIN_URL = "https://accounts.brillion.geappliances.com"
API_URL = "https://api.brillion.geappliances.com"
SECURE_URL = "https://secure.brillion.geappliances.com"

LOGIN_REGIONS = {
  "US": "us-east-1",
  "EU": "eu-west-1"
}
LOGIN_REGION_COOKIE_NAME = "abgea_region"
LOGIN_COOKIE_DOMAIN = "accounts.brillion.geappliances.com"

# MFA verification-code challenge endpoints (distinct from the MFA
# *enrollment* nudge, which is handled/skipped automatically during login).
MFA_OPTIONS_PATH = "/account/active/security/verify/options"
MFA_SENDTOTP_PATH = "/account/active/security/verify/sendtotp"
MFA_SENDTOTP_PROCESS_PATH = "/account/active/security/verify/sendtotp/process?emailType=MFA_VERIFICATION"
MFA_VERIFY_PATH = "/account/active/security/verify/totpcode/process"

# Client connection, retry, and token refresh defaults
CLIENT_MAX_RETRIES = 3
CLIENT_RETRY_INTERVAL = 5
CLIENT_MAX_RETRY_INTERVAL = 60
CLIENT_BACKOFF_FACTOR = 2.0
CLIENT_TOKEN_REFRESH_BUFFER = 60

EVENT_ADD_APPLIANCE = "add_appliance"
EVENT_APPLIANCE_INITIAL_UPDATE = "appliance_got_type"
EVENT_APPLIANCE_STATE_CHANGE = "appliance_state_change"
EVENT_APPLIANCE_AVAILABLE = "appliance_available"
EVENT_APPLIANCE_UNAVAILABLE = "appliance_unavailable"
EVENT_APPLIANCE_UPDATE_RECEIVED = "appliance_update_received"
EVENT_APPLIANCE_NOTIFICATION_RECEIVED = "appliance_notification_received"
EVENT_COMMAND_RESPONSE = "command_response"
EVENT_CONNECTED = "connected"
EVENT_DISCONNECTED = "disconnected"
EVENT_GOT_APPLIANCE_LIST = "got_appliance_list"
EVENT_GOT_APPLIANCE_FEATURES = "got_appliance_features"
EVENT_STATE_CHANGED = "state_changed"
EVENT_TOKEN_REFRESHED = "token_refreshed"
