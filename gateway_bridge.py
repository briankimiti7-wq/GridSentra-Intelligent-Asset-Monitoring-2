"""Run separately: python gateway_bridge.py private_mapping.json. No writes to field devices."""
import sys,json,time,asyncio
from gridsentra.config import Config
from gridsentra.protocols import modbus_read,opcua_read,mqtt_event
from gridsentra.registry import organisations

def main():
    cfg=Config.load(); spec=json.load(open(sys.argv[1],encoding='utf-8')); org=spec['organisation']
    if cfg.source!='jsonl' or org not in organisations(cfg):raise ValueError('Requires mapped organisation and JSONL acquisition')
    path=cfg.data/'inbox'/(org.lower()+'.jsonl');path.parent.mkdir(parents=True,exist_ok=True)
    def append(e):
        with path.open('a',encoding='utf-8') as f:f.write(json.dumps(e)+'\n')
    if spec['protocol']=='mqtt':
        import paho.mqtt.client as mqtt
        mapping={m['topic']:m['point'] for m in spec['mappings']}; c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        c.tls_set();
        def connected(client,userdata,flags,reason,properties):
            if reason==0:
                for topic in mapping:client.subscribe(topic)
        def message(client,userdata,msg):
            if msg.topic in mapping:
                try:append(mqtt_event(msg.payload,mapping[msg.topic]))
                except (ValueError,KeyError,TypeError):pass
        c.on_connect=connected;c.on_message=message;c.connect(spec['host'],spec.get('port',8883));c.loop_forever()
    else:
        async def opc():
            async for e in opcua_read(spec['url'],spec['mappings']):append(e)
        while True:
            if spec['protocol']=='modbus':
                for e in modbus_read(spec['host'],spec.get('port',502),spec['mappings']):append(e)
            elif spec['protocol']=='opcua':asyncio.run(opc())
            else:raise ValueError('Unknown protocol')
            time.sleep(max(2,int(spec.get('interval',15))))
if __name__=='__main__':main()
