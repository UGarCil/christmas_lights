# christmas-lights

Capture whatever is playing on this Windows PC and stream bass / treble
brightness to a D1 mini fairy-light controller over WiFi (UDP).

String A (D5) follows the bass, string B (D6) follows the treble.

## Setup

```sh
pip install -e .
```

## Run

```sh
christmas-lights                    # uses fairylights.local
christmas-lights 192.168.1.42       # or the IP from the Serial Monitor
```

Or run the module directly:

```sh
python main.py
```

Stop with Ctrl+C.
"# christmas_lights" 
