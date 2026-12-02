"""
Inventory Service Configuration Module

Values that depend on team decisions or on how the parts of the system talk to each other.
When the team changes one of them (route prefix, header names, roles), change it here only.

Author: Zacchary Bedard-Chenier
Date: 27/11/2026
Version: 1.0
"""

# Public prefix of the routes (team convention: /api/v1/<service>)
API_PREFIX = '/api/v1/inventory'

# Headers added by the API Gateway, and the role values it sends (always lowercase)
USER_ID_HEADER = 'X-User-Id'
USER_ROLE_HEADER = 'X-User-Role'
EMPLOYEE_ROLE = 'employee'
MANAGER_ROLE = 'manager'
ROLES = (EMPLOYEE_ROLE, MANAGER_ROLE)

# Port expected by the gateway (INVENTORY_SERVICE_URL), used by main.py to start the service
PORT = 8002
