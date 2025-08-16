import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from .models import Tree

User = get_user_model()

class TreeConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.tree_id = self.scope['url_route']['kwargs']['tree_id']
        self.tree_group_name = f'tree_{self.tree_id}'
        
        # Vérifier les permissions
        user = self.scope['user']
        if user.is_anonymous:
            await self.close()
            return
            
        has_access = await self.check_tree_access(user, self.tree_id)
        if not has_access:
            await self.close()
            return

        # Rejoindre le groupe
        await self.channel_layer.group_add(
            self.tree_group_name,
            self.channel_name
        )

        await self.accept()

    async def disconnect(self, close_code):
        # Quitter le groupe
        await self.channel_layer.group_discard(
            self.tree_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        text_data_json = json.loads(text_data)
        message_type = text_data_json['type']
        
        # Diffuser le message à tous les clients connectés à cet arbre
        await self.channel_layer.group_send(
            self.tree_group_name,
            {
                'type': 'tree_update',
                'message': text_data_json,
                'user': self.scope['user'].username
            }
        )

    async def tree_update(self, event):
        message = event['message']
        user = event['user']
        
        # Envoyer le message au WebSocket
        await self.send(text_data=json.dumps({
            'type': message['type'],
            'data': message.get('data', {}),
            'user': user,
            'timestamp': message.get('timestamp')
        }))

    @database_sync_to_async
    def check_tree_access(self, user, tree_id):
        try:
            tree = Tree.objects.get(id=tree_id)
            return (tree.owner == user or 
                   tree.permissions.filter(user=user).exists())
        except Tree.DoesNotExist:
            return False