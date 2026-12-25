from rest_framework import serializers

from team.models import TeamMember


class TeamMemberSerializer(serializers.ModelSerializer):
    photo = serializers.SerializerMethodField()

    class Meta:
        model = TeamMember
        fields = ["slug", "name", "designation", "bio", "photo", "social_links"]

    def get_photo(self, obj):
        if not obj.photo:
            return ""
        request = self.context.get("request")
        return request.build_absolute_uri(obj.photo.url) if request else obj.photo.url
