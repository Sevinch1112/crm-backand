from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticatedOrReadOnly

class StatisticsView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request):
        data = {
            "students_count": 120,
            "teachers_count": 15,
            "courses_count": 8,
            "groups_count": 25,
        }
        return Response(data)
