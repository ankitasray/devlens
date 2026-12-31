
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .services import (
    get_developer_analytics,
    get_contribution_heatmap,
    get_developer_insights,
)
from .pull_request_analytics import get_pull_request_analytics
from .review_analytics import get_review_analytics


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    return Response({
        "status": "success",
        "message": "DevLens API is running!",
        "version": "1.0.0",
    })


@api_view(["GET"])
def developer_analytics(request):
    return Response(
        get_developer_analytics(request.user)
    )


@api_view(["GET"])
def contribution_heatmap(request):
    return Response(
        get_contribution_heatmap(request.user)
    )


@api_view(["GET"])
def developer_insights(request):
    return Response(
        get_developer_insights(request.user)
    )


@api_view(["GET"])
def pull_request_analytics(request):
    return Response(
        get_pull_request_analytics(request.user)
    )


@api_view(["GET"])
def review_analytics(request):
    return Response(
        get_review_analytics(request.user)
    )
