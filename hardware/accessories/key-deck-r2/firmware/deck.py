"""Key Deck R2. Positions use millimetres up from the Pocket's bottom edge."""
CHAIN = (1,2,3,4,5,10,9,8,7,6,11,12,13,14,15,20,19,18,17,16)
HEIGHTS = tuple(70.77 - 17*((n-1)//5) for n in CHAIN) + (16.5,91.5,141.5,141.5,91.5,16.5)
USB_LED_MA = 28
DOCK_LED_MA = 8

def render(elapsed, hits, now, docked):
    """Return wire order GRB bytes. The budget covers emitted light, excluding idle logic."""
    frame = bytearray(3 * len(HEIGHTS))
    draw = 0.0
    for i,height in enumerate(HEIGHTS):
        head = max(0.0, 1.0 - abs(height - (elapsed*82-14))/22)
        tail = max(0.0, 1.0 - abs(height - (elapsed*82-36))/27)
        red, green, blue = 14*tail, 95*head**2+6*tail, 72*head+28*tail
        if i < len(CHAIN):
            age = max(0.0, now-hits[CHAIN[i]-1])
            key = max(0.0, 1.0-age/.48)**2
            red += 130*key
            green += 64*key
            blue += 14*key
        pos = 3*i
        frame[pos:pos+3] = bytes((int(green),int(red),int(blue)))
        draw += sum(frame[pos:pos+3]) * (5 if i < 20 else 20) / 255
    budget = DOCK_LED_MA if docked else USB_LED_MA
    if draw > budget:
        for i,value in enumerate(frame):
            frame[i] = int(value * budget/draw)
    return frame
