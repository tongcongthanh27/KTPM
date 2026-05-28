"""Track view — Django REST Framework.

Replaces api/track.py (FastAPI router).
Behavior tracking enables recording user interactions to Neo4j.
"""

from __future__ import annotations

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from services.db_service import log_user_action


class TrackView(APIView):
    """Tracking endpoint — POST /track."""

    def post(self, request: Request) -> Response:
        user_id = request.data.get("user_id") or request.data.get("customer_id")
        product_id = request.data.get("product_id")
        action = request.data.get("action")
        timestamp = request.data.get("timestamp")

        if not user_id or not product_id or not action:
            return Response(
                {
                    "status": "error",
                    "message": "user_id, product_id, and action are required fields."
                },
                status=400
            )

        success = log_user_action(
            user_id=str(user_id),
            product_id=str(product_id),
            action=str(action),
            timestamp=timestamp
        )

        if success:
            return Response(
                {
                    "status": "success",
                    "message": f"Action '{action}' logged successfully for user '{user_id}' on product '{product_id}'."
                }
            )
        else:
            return Response(
                {
                    "status": "error",
                    "message": "Failed to log action to Neo4j."
                },
                status=500
            )
