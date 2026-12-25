from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .serializers import LoginSerializer, UserSerializer


class LoginView(TokenObtainPairView):
    """POST username + password -> access token, refresh token and user info."""

    serializer_class = LoginSerializer


class MeView(APIView):
    """GET the logged-in user. The frontend calls this to restore a session after a page reload."""

    def get(self, request):
        return Response(UserSerializer(request.user).data)
