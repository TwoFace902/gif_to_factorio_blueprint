import cv2
from PIL import Image
import numpy
import math
import jsonpickle
import zlib
import base64
from lowercase_booleans import true, false

# Helper function to convert RGBA into Factorio's Packed RGB format. -1 is used as a special code to indicate fully alpha to turn off the lamp.
def calculatePackedRGB(input):
    if input[3] == 0:
        return -1
    else:
        return int(input[0] * 65536 + input[1] * 256 + input[2])

#Buncha classes to emulate Factorio's relevant class structures
class filter:
    def __init__(self, index, type, name, quality, comparator, count):
        self.index = index
        self.type = type
        self.name = name
        self.quality = quality
        self.comparator = comparator
        self.count = count
    index: int
    type: str
    name: str
    quality: str
    comparator: str
    count: int

class position:
    def __init__(self, x, y):
        self.x = x
        self.y = y
    x: int
    y: int

class section:
    def __init__(self, index, filters):
        self.index = index
        self.filters = filters
    index: int
    filters: list

class sections:
    def __init__(self, sections):
        self.sections = sections
    sections: list

class control_behavior:
    def __init__(self, sections):
        self.sections = sections
    sections: sections

class entity:
    def __init__(self, entity_number, name, position, control_behavior):
        self.entity_number = entity_number
        self.name = name
        self.position = position
        self.control_behavior = control_behavior
    entity_number: int
    name: str
    position: position
    control_behavior: control_behavior

class first_signal:
    def __init__(self, type, name):
        self.type = type
        self.name = name
    type: str
    name: str

class circuit_condition:
    def __init__(self, first_signal, constant, comparator, compare_type):
        self.first_signal = first_signal
        self.constant = constant
        self.comparator = comparator
        self.compare_type = compare_type
    first_signal: first_signal
    constant: int
    comparator: str
    compare_type: str

class rgb_signal:
    def __init__(self, type, name):
        self.type = type
        self.name = name
    type: str
    name: str

class outputs:
    def __init__(self, signal):
        self.signal = signal
    signal: first_signal;

class control_behavior_lamp:
    def __init__(self, circuit_enabled, circuit_condition, use_colors, rgb_signal, color_mode):
        self.circuit_enabled = circuit_enabled
        self.circuit_condition = circuit_condition
        self.use_colors = use_colors
        self.rgb_signal = rgb_signal
        self.color_mode = color_mode
    circuit_enabled: bool
    circuit_condition: circuit_condition
    use_colors: bool
    rgb_signal: rgb_signal
    color_mode: int

class decider_conditions:
    def __init__(self, conditions, outputs):
        self.conditions = conditions
        self.outputs = outputs
    conditions: list
    outputs: list

class control_behavior_decider:
    def __init__(self, decider_conditions):
        self.decider_conditions = decider_conditions
    decider_conditions: decider_conditions

class entity_decider:
    def __init__(self, entity_number, name, position, direction, control_behavior):
        self.entity_number = entity_number
        self.name = name
        self.position = position
        self.direction = direction
        self.control_behavior = control_behavior
    entity_number: int
    name: str
    position: position
    direction: int
    control_behavior: control_behavior_decider

class entity_lamp:
    def __init__(self, entity_number, name, position, control_behavior, always_on):
        self.entity_number = entity_number
        self.name = name
        self.position = position
        self.control_behavior = control_behavior
        self.always_on = always_on
    entity_number: int
    name: str
    position: position
    control_behavior: control_behavior_lamp
    always_on: bool

class signal:
    def __init__(self, name):
        self.name = name
    name = str

class icon:
    def __init__(self, signal, index):
        self.signal = signal
        self.index = index
    signal: signal
    index: int

class blueprint:
    def __init__(self, icons, entities, wires, item):
        self.icons = icons
        self.entities = entities
        self.wires = wires
        self.item = item
    icons: list
    entities: list
    wires: list
    item: str

class yaboi:
    def __init__(self, blueprint):
        self.blueprint = blueprint
    blueprint: blueprint

# Hardcoded signal list. This corresponds with each 'line' of signals. TODO: Expand this to support wider images
signalList = ["signal-0","signal-1","signal-2","signal-3","signal-4","signal-5","signal-6","signal-7","signal-8","signal-9","signal-A","signal-B","signal-C","signal-D","signal-E","signal-F","signal-G","signal-H","signal-I","signal-J","signal-K","signal-L","signal-M","signal-N","signal-O","signal-P","signal-Q","signal-R","signal-S","signal-T","signal-U","signal-V","signal-W","signal-X","signal-Y","signal-Z","signal-comma","signal-letter-dot","signal-exclamation-mark","signal-question-mark","signal-colon","signal-slash","signal-apostrophe","signal-quotation-mark","signal-ampersand","signal-circumflex-accent","signal-number-sign","signal-percent","signal-plus","signal-minus","signal-multiplication","signal-division","signal-equal","signal-not-equal","signal-less-than","signal-greater-than","signal-less-than-or-equal-to","signal-greater-than-or-equal-to","signal-left-parenthesis","signal-right-parenthesis","signal-red","signal-green","signal-blue","signal-cyan","signal-pink","signal-yellow","signal-white","signal-grey","signal-black","signal-deny","signal-no-entry","signal-heart","signal-alert","signal-star","signal-info","shape-vertical","shape-horizontal","shape-curve","shape-curve-2","shape-corner","shape-corner-2","shape-t","shape-t-2","shape-cross","shape-diagonal-cross","shape-diagonal","shape-diagonal-2","shape-curve-3","shape-curve-4","shape-corner-4","shape-corner-3","shape-t-4","shape-t-3","shape-circle","signal-dot","up-arrow","up-right-arrow","right-arrow","down-right-arrow","down-arrow","down-left-arrow","left-arrow","up-left-arrow","signal-rightwards-leftwards-arrow","signal-upwards-downwards-arrow","signal-shuffle","signal-left-right-arrow","signal-up-down-arrow","signal-clockwise-circle-arrow","signal-anticlockwise-circle-arrow","signal-input","signal-output","signal-fuel","signal-lightning","signal-battery-low","signal-battery-mid-level","signal-battery-full","signal-radioactivity","signal-thermometer-blue","signal-thermometer-red","signal-fire","signal-snowflake","signal-explosion","signal-liquid","signal-stack-size","signal-recycle","signal-trash-bin","signal-science-pack","signal-map-marker","signal-white-flag","signal-lock","signal-unlock","signal-speed","signal-clock","signal-hourglass","signal-alarm","signal-sun","signal-moon","signal-mining","signal-skull","signal-damage","signal-weapon","signal-ghost"]

# Meat and bones, Open a gif, take each frame, and convert it into a column of constant combinators providing the packedRGB data. Feed those combinators into decider combinators that have built-in clocking. TODO: Add clock as part of blueprint
filename = input("Input file to convert: ")
if filename == '':
    filename = 'test.gif'
gifImg = Image.open(filename)
entityList = []
wireList = []
entity_number = 1
curX = 0
startTime = 0
endTime = 20
for a in range(gifImg.n_frames):
    curY = 0

    gifImg.seek(a)
    img = numpy.array(gifImg.convert('RGBA'))
    
    for hLine in img:
        filterList = []
        curIndex = 1
        for pixel in hLine:
            filterList.append(filter(curIndex, "virtual", signalList[curIndex-1], "normal", "=", calculatePackedRGB(pixel)))
            curIndex = curIndex + 1
        entityList.append(entity(entity_number, "constant-combinator", position(curX, curY), control_behavior((sections([section(1, filterList)])))))
        entity_number = entity_number + 1
        curX = curX + 2
        entityList.append(entity_decider(entity_number, "decider-combinator", position(curX, curY), 4, control_behavior_decider(decider_conditions([circuit_condition(first_signal("virtual", "signal-check"), startTime, "≥", "or"), circuit_condition(first_signal("virtual", "signal-check"), endTime, "<", "and")],[outputs(first_signal("virtual", "signal-everything"))]))))
        wireList.append([entity_number - 1, 2, entity_number, 2])
        entity_number = entity_number + 1
        curY = curY + 1
        curX = curX - 2
    curX = curX + 3
    startTime = startTime + 20
    endTime = endTime + 20
maxY = curY
curY = 0
curX = curX + 1
for i in range(2, maxY * (gifImg.n_frames - 1) * 2 + 1, 2):
    wireList.append([i, 1, i + maxY * 2, 1])
    wireList.append([i, 4, i + maxY * 2, 4])
for i in range(2, maxY * 2, 2):
    wireList.append([i, 1, i + 2, 1])

connection1start = entity_number - maxY * 2 + 1
deciderIndices = []
for i in range(maxY):
    deciderIndices.append(entity_number)
    entityList.append(entity_decider(entity_number, "decider-combinator", position(curX, curY), 4, control_behavior_decider(decider_conditions([circuit_condition(first_signal("item", "wooden-chest"), 0, "=", "or")],[outputs(first_signal("virtual", "signal-everything"))]))))
    entity_number = entity_number + 1
    curY = curY + 1

cnt = 0
for i in range(connection1start, deciderIndices[0], 2):
    wireList.append([i, 4, deciderIndices[cnt], 2])
    cnt = cnt + 1
curY = 0
curX = curX + 1
startX = curX

for h in range(maxY):
    wireList.append([deciderIndices[h], 4, entity_number, 2])
    for i in range(curIndex - 1):
        entityList.append(entity_lamp(entity_number, "small-lamp", position(curX, curY), control_behavior_lamp(true, circuit_condition(first_signal("virtual", signalList[i]), -1, "≠", "or"), true, rgb_signal("virtual", signalList[i]), 2), true))
        if i != 0:
            wireList.append([entity_number - 1, 2, entity_number,2])
        entity_number = entity_number + 1
        curX = curX + 1
    curY = curY + 1
    curX = startX


output = yaboi(blueprint([icon(signal("constant-combinator"), 1)], entityList, wireList, "blueprint"))

jsonVer = jsonpickle.encode(output, unpicklable=False)

open("rawoutput.txt", "w").write(jsonVer)

zlibVer = zlib.compress(jsonVer.encode(), level=9)
b64Ver = base64.standard_b64encode(zlibVer)

f = open('output.txt', 'wb')
f.write("0".encode())
f.write(b64Ver)