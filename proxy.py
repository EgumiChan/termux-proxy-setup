import socketserver
import http.server
import base64

# --- 【設定】認証情報とポート番号を定義 ---
# ここに設定したいユーザー名とパスワードを入力してください
PROXY_USER = "user"  # 任意のユーザー名
PROXY_PASS = "pass"  # 任意のパスワード
PROXY_PORT = 8080             # 使用するポート番号

class AuthProxyHandler(http.server.SimpleHTTPRequestHandler):
    """認証機能を追加したプロキシハンドラー"""
    
    def do_CONNECT(self):
        """HTTPS (CONNECTメソッド) の処理"""
        # 認証チェック
        if not self.check_auth():
            return

        # 接続先ホストとポートの取得
        host, port = self.path.split(':')
        port = int(port)
        
        # 接続の試行
        try:
            # ターゲットサーバーへの接続
            server_socket = socketserver.socket.create_connection((host, port))
            
            # クライアントへの接続成功応答 (HTTP 200)
            self.send_response(200, "Connection Established")
            self.end_headers()
            
            # クライアントとサーバー間の双方向通信を中継
            self.relay_connection(self.connection, server_socket)

        except Exception as e:
            self.send_error(503, f"Can't connect to target: {e}")

    def do_GET(self):
        """HTTP (GETメソッド) の処理 (簡易実装)"""
        # 認証チェック
        if not self.check_auth():
            return
        
        # 簡易的な応答 (プロキシとしては不十分)
        # 本格的なHTTPプロキシ実装は複雑なため、ここではCONNECTのみを推奨
        self.send_error(501, "Not Implemented (Use CONNECT for browsing)")

    def check_auth(self):
        """Basic認証ヘッダーのチェック"""
        auth_header = self.headers.get('Proxy-Authorization')
        
        if not auth_header:
            # 認証ヘッダーがない場合、認証を要求する
            self.send_response(407)  # Proxy Authentication Required
            self.send_header('Proxy-Authenticate', 'Basic realm="Proxy Auth"')
            self.end_headers()
            return False

        try:
            # Basic認証のデコード
            auth_type, auth_data = auth_header.split()
            if auth_type.lower() == 'basic':
                decoded_credentials = base64.b64decode(auth_data).decode('utf-8')
                username, password = decoded_credentials.split(':')
                
                # 認証情報の照合
                if username == PROXY_USER and password == PROXY_PASS:
                    return True
        except Exception:
            pass
        
        # 認証失敗
        self.send_error(403, "Authentication Failed")
        return False

    def relay_connection(self, source, destination):
        """ソケット間でデータを中継する関数"""
        import select
        
        # 双方向の通信を監視し、データを転送し続ける
        while True:
            rlist, _, _ = select.select([source, destination], [], [])
            
            if source in rlist:
                data = source.recv(4096)
                if not data:
                    break
                destination.sendall(data)
            
            if destination in rlist:
                data = destination.recv(4096)
                if not data:
                    break
                source.sendall(data)

# --- サーバーの実行 ---
try:
    # サーバーのアドレスは「すべてのインターフェース」を意味する '' を使う
    server_address = ('', PROXY_PORT)
    httpd = socketserver.ThreadingTCPServer(server_address, AuthProxyHandler)
    
    print(f":white_check_mark: 認証付きプロキシサーバーをポート {PROXY_PORT} で起動しました")
    print(f"ユーザー名: {PROXY_USER}, パスワード: {PROXY_PASS}")
    print("PC側のプロキシ設定に、このスマホのIPアドレスとポートを入力してください。")
    
    # サーバーを永続的に実行
    httpd.serve_forever()

except KeyboardInterrupt:
    print("\nサーバーを停止します。")
    httpd.shutdown()
except Exception as e:
    print(f"エラーが発生しました: {e}")
