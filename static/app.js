let ws = new WebSocket("ws://" + location.host + "/ws");
ws.onmessage = (msg) => {
    document.getElementById("status").innerText =
        JSON.stringify(JSON.parse(msg.data), null, 2);
};
