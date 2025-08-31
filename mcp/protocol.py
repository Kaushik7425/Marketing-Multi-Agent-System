import asyncio
import json
import uuid
from typing import Dict, Any, Optional, Callable
from datetime import datetime
import websockets
from aiohttp import web, WSMsgType
import logging

logger = logging.getLogger(__name__)


class MCPMessage:
    """JSON-RPC 2.0 message structure for MCP protocol."""
    
    def __init__(self, method: str, params: Dict[str, Any] = None, id: str = None):
        self.jsonrpc = "2.0"
        self.method = method
        self.params = params or {}
        self.id = id or str(uuid.uuid4())
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "jsonrpc": self.jsonrpc,
            "method": self.method,
            "params": self.params,
            "id": self.id
        }
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict())


class MCPResponse:
    """JSON-RPC 2.0 response structure."""
    
    def __init__(self, id: str, result: Any = None, error: Dict[str, Any] = None):
        self.jsonrpc = "2.0"
        self.id = id
        self.result = result
        self.error = error
    
    def to_dict(self) -> Dict[str, Any]:
        response = {
            "jsonrpc": self.jsonrpc,
            "id": self.id
        }
        if self.error:
            response["error"] = self.error
        else:
            response["result"] = self.result
        return response
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict())


class MCPServer:
    """MCP Server implementation supporting HTTP and WebSocket transports."""
    
    def __init__(self, host: str = "localhost", http_port: int = 8002, ws_port: int = 8001):
        self.host = host
        self.http_port = http_port
        self.ws_port = ws_port
        self.handlers: Dict[str, Callable] = {}
        self.websocket_connections: Dict[str, websockets.WebSocketServerProtocol] = {}
        self.resources: Dict[str, Any] = {}
        
    def register_handler(self, method: str, handler: Callable):
        """Register a method handler."""
        self.handlers[method] = handler
    
    def register_resource(self, uri: str, resource: Any):
        """Register a resource for access."""
        self.resources[uri] = resource
    
    async def handle_message(self, message_data: Dict[str, Any], transport: str = "http") -> MCPResponse:
        """Handle incoming JSON-RPC message."""
        try:
            method = message_data.get("method")
            params = message_data.get("params", {})
            msg_id = message_data.get("id")
            
            if method not in self.handlers:
                return MCPResponse(
                    id=msg_id,
                    error={"code": -32601, "message": f"Method not found: {method}"}
                )
            
            # Log the call
            await self._log_rpc_call(msg_id, method, params, transport)
            
            # Execute handler
            start_time = datetime.now()
            result = await self.handlers[method](params)
            duration_ms = int((datetime.now() - start_time).total_seconds() * 1000)
            
            # Log completion
            await self._log_rpc_completion(msg_id, duration_ms, 200)
            
            return MCPResponse(id=msg_id, result=result)
            
        except Exception as e:
            logger.error(f"Error handling message: {e}")
            return MCPResponse(
                id=message_data.get("id"),
                error={"code": -32603, "message": f"Internal error: {str(e)}"}
            )
    
    async def _log_rpc_call(self, rpc_id: str, method: str, params: Dict, transport: str):
        """Log RPC call for monitoring."""
        # This would integrate with the database logging
        logger.info(f"RPC Call: {rpc_id} - {method} via {transport}")
    
    async def _log_rpc_completion(self, rpc_id: str, duration_ms: int, status_code: int):
        """Log RPC completion for monitoring."""
        logger.info(f"RPC Complete: {rpc_id} - {duration_ms}ms - {status_code}")
    
    async def start_http_server(self):
        """Start HTTP transport server."""
        app = web.Application()
        app.router.add_post('/mcp', self.handle_http_request)
        app.router.add_get('/mcp/resources', self.list_resources)
        app.router.add_get('/mcp/resources/{uri}', self.get_resource)
        
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, self.host, self.http_port)
        await site.start()
        logger.info(f"MCP HTTP server started on {self.host}:{self.http_port}")
    
    async def handle_http_request(self, request: web.Request) -> web.Response:
        """Handle HTTP JSON-RPC request."""
        try:
            data = await request.json()
            response = await self.handle_message(data, "HTTP")
            return web.json_response(response.to_dict())
        except Exception as e:
            error_response = MCPResponse(
                id=None,
                error={"code": -32700, "message": "Parse error"}
            )
            return web.json_response(error_response.to_dict(), status=400)
    
    async def list_resources(self, request: web.Request) -> web.Response:
        """List available resources."""
        resource_list = [
            {"uri": uri, "type": type(resource).__name__}
            for uri, resource in self.resources.items()
        ]
        return web.json_response({"resources": resource_list})
    
    async def get_resource(self, request: web.Request) -> web.Response:
        """Get specific resource."""
        uri = request.match_info['uri']
        if uri not in self.resources:
            return web.json_response({"error": "Resource not found"}, status=404)
        
        # This would serialize the resource appropriately
        return web.json_response({"uri": uri, "data": str(self.resources[uri])})
    
    async def start_websocket_server(self):
        """Start WebSocket transport server."""
        async def handle_websocket(websocket, path):
            connection_id = str(uuid.uuid4())
            self.websocket_connections[connection_id] = websocket
            logger.info(f"WebSocket connection established: {connection_id}")
            
            try:
                async for message in websocket:
                    try:
                        data = json.loads(message)
                        response = await self.handle_message(data, "WebSocket")
                        await websocket.send(response.to_json())
                    except json.JSONDecodeError:
                        error_response = MCPResponse(
                            id=None,
                            error={"code": -32700, "message": "Parse error"}
                        )
                        await websocket.send(error_response.to_json())
            except websockets.exceptions.ConnectionClosed:
                logger.info(f"WebSocket connection closed: {connection_id}")
            finally:
                del self.websocket_connections[connection_id]
        
        start_server = websockets.serve(handle_websocket, self.host, self.ws_port)
        await start_server
        logger.info(f"MCP WebSocket server started on {self.host}:{self.ws_port}")
    
    async def start(self):
        """Start both HTTP and WebSocket servers."""
        await asyncio.gather(
            self.start_http_server(),
            self.start_websocket_server()
        )


class MCPClient:
    """MCP Client for agent-to-agent communication."""
    
    def __init__(self, server_url: str = "http://localhost:8002"):
        self.server_url = server_url
        self.websocket = None
    
    async def call_method(self, method: str, params: Dict[str, Any] = None) -> Any:
        """Call a method on the MCP server."""
        message = MCPMessage(method, params)
        
        if self.server_url.startswith("ws://"):
            return await self._call_websocket(message)
        else:
            return await self._call_http(message)
    
    async def _call_http(self, message: MCPMessage) -> Any:
        """Make HTTP JSON-RPC call."""
        import aiohttp
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{self.server_url}/mcp",
                json=message.to_dict()
            ) as response:
                data = await response.json()
                if "error" in data:
                    raise Exception(f"RPC Error: {data['error']}")
                return data.get("result")
    
    async def _call_websocket(self, message: MCPMessage) -> Any:
        """Make WebSocket JSON-RPC call."""
        if not self.websocket:
            self.websocket = await websockets.connect(self.server_url)
        
        await self.websocket.send(message.to_json())
        response_data = await self.websocket.recv()
        response = json.loads(response_data)
        
        if "error" in response:
            raise Exception(f"RPC Error: {response['error']}")
        return response.get("result")
    
    async def close(self):
        """Close WebSocket connection if open."""
        if self.websocket:
            await self.websocket.close()
            self.websocket = None
