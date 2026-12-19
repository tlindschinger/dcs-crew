# Generates NavigatorWindow.dlg for MosquitoCrew v0.7
W=480
def editbox(name,x,y,w,h,text="",readonly=True,multiline=False,bg="0x000000a0",fs=12,lh=11,tab=80,visible=True,ind=8):
    p=" "*ind
    return f'''{p}["{name}"] = {{
{p}    ["params"] = {{
{p}        ["acceptDecimalPoint"] = false,
{p}        ["bounds"] = {{ ["h"] = {h}, ["w"] = {w}, ["x"] = {x}, ["y"] = {y} }},
{p}        ["enabled"] = true,
{p}        ["multiline"] = {str(multiline).lower()},
{p}        ["numeric"] = false,
{p}        ["password"] = false,
{p}        ["readOnly"] = {str(readonly).lower()},
{p}        ["tabOrder"] = {tab},
{p}        ["text"] = "{text}",
{p}        ["textWrapping"] = {str(multiline).lower()},
{p}        ["tooltip"] = "",
{p}        ["visible"] = {str(visible).lower()},
{p}        ["zindex"] = 0
{p}    }},
{p}    ["skin"] = {{
{p}        ["params"] = {{ ["name"] = "editBoxNew" }},
{p}        ["states"] = {{
{p}            ["released"] = {{
{p}                [1] = {{
{p}                    ["bkg"] = {{ ["center_center"] = "{bg}" }},
{p}                    ["text"] = {{ ["font"] = "CONSOLA.TTF", ["fontSize"] = {fs}, ["lineHeight"] = {lh} }}
{p}                }}
{p}            }}
{p}        }}
{p}    }},
{p}    ["type"] = "EditBox"
{p}}},
'''
def button(name,x,y,w,text,tip="",h=24,ind=16):
    p=" "*ind
    return f'''{p}["{name}"] = {{
{p}    ["params"] = {{
{p}        ["bounds"] = {{ ["h"] = {h}, ["w"] = {w}, ["x"] = {x}, ["y"] = {y} }},
{p}        ["enabled"] = true,
{p}        ["tabOrder"] = 0,
{p}        ["text"] = "{text}",
{p}        ["tooltip"] = "{tip}",
{p}        ["visible"] = true,
{p}        ["zindex"] = 1
{p}    }},
{p}    ["skin"] = {{ ["params"] = {{ ["name"] = "buttonSkinAwacs" }} }},
{p}    ["type"] = "Button"
{p}}},
'''
def panel(name,y,h,children,visible=True):
    return f'''        ["{name}"] = {{
            ["children"] = {{
{children}            }},
            ["params"] = {{
                ["bounds"] = {{ ["h"] = {h}, ["w"] = {W}, ["x"] = 0, ["y"] = {y} }},
                ["enabled"] = true,
                ["text"] = "",
                ["tooltip"] = "",
                ["visible"] = {str(visible).lower()},
                ["zindex"] = 0
            }},
            ["skin"] = {{ ["params"] = {{ ["name"] = "panelSkin" }} }},
            ["type"] = "Panel"
        }},
'''
NAV_Y,NAV_H=0,48
PANEL_Y,PANEL_H=50,178
BOX_Y,BOX_H=PANEL_Y+PANEL_H+2,28
WIN_H=BOX_Y+BOX_H+22
# menu panel
m=editbox("MenuTitle",0,0,240,24,"Navigator menu",tab=82,ind=16)
m+=button("BtnBack",244,0,76,"Back","Up one level")
m+=button("BtnPrev",324,0,76,"< Prev","Previous page")
m+=button("BtnNext",404,0,74,"Next >","Next page")
for i in range(10):
    r,c=divmod(i,2)
    m+=button(f"Menu{i+1}",3 if c==0 else 241,26+25*r,234,"")
# settings panel
s=editbox("LblVol",3,2,200,24,"Voice volume: 100%",ind=16)
s+=button("BtnVolDown",207,2,60,"-","Quieter (20% steps)")
s+=button("BtnVolUp",271,2,60,"+","Louder (20% steps)")
s+=button("BtnVolTest",335,2,140,"Test voice","Play the greeting at this volume")
s+=editbox("LblHk1",3,28,200,24,"Show/hide window",ind=16)
s+=editbox("EditHk1",207,28,268,24,"",readonly=False,bg="0x202020e0",tab=83,ind=16)
s+=editbox("LblHk2",3,54,200,24,"Sound test",ind=16)
s+=editbox("EditHk2",207,54,268,24,"",readonly=False,bg="0x202020e0",tab=84,ind=16)
s+=editbox("LblHk3",3,80,200,24,"Show/hide strip map",ind=16)
s+=editbox("EditHk3",207,80,268,24,"",readonly=False,bg="0x202020e0",tab=85,ind=16)
s+=button("BtnApply",3,106,150,"Apply hotkeys","Use the hotkeys typed above")
s+=button("BtnDefaults",157,106,150,"Default hotkeys","Ctrl+Shift+n, Ctrl+Shift+m and Ctrl+Shift+j")
s+=button("BtnBridge",311,106,80,"Flag test","Set flag 7720 = 1; the mod should play bombs_away.ogg")
s+=button("BtnOwnship",395,106,80,"Own a/c","Read heading, height and speed from your aircraft")
s+=editbox("SetInfo",0,132,480,46,"",multiline=True,ind=16)
b=button("BtnSoundTest",3,2,92,"Sound test","Play the next file in the Sounds folder")
b+=button("BtnStop",98,2,92,"Stop","Stop the voice")
b+=button("BtnMap",193,2,92,"Map","Show/hide the strip-map window")
b+=button("BtnSettings",288,2,92,"Settings","Switch between the Navigator menu and Settings")
b+=button("BtnClose",383,2,94,"Close","Hide the window")
out=f'''-- NavigatorWindow.dlg  (MosquitoCrew v0.7 - size must match WIN_W/WIN_H in the hook: {W} x {WIN_H})
-- Layout for the Navigator window. Format copied from DCS-Scratchpad.
-- MenuBox and SetBox share the same space; the hook shows one at a time.
dialog = {{
    ["type"] = "Window",
    ["params"] = {{
        ["bounds"] = {{ [1] = {{ ["h"] = {WIN_H}, ["w"] = {W}, ["x"] = 0, ["y"] = 0 }} }},
        ["draggable"] = true,
        ["enabled"] = true,
        ["hasCursor"] = true,
        ["lockFlow"] = false,
        ["modal"] = false,
        ["offscreen"] = false,
        ["resizable"] = false,
        ["zOrder"] = 112,
        ["text"] = "Navigator"
    }},
    ["skin"] = {{
        ["params"] = {{ ["name"] = "windowSkin" }},
        ["skins"] = {{
            ["header"] = {{
                ["skinData"] = {{
                    ["params"] = {{
                        ["hasCloseButton"] = false,
                        ["insets"] = {{ ["bottom"] = 2, ["left"] = 2, ["right"] = 2, ["top"] = 2 }}
                    }},
                    ["states"] = {{
                        ["released"] = {{
                            [1] = {{ ["bkg"] = {{ ["center_center"] = "0x00000066" }}, ["text"] = {{ ["color"] = "0xffffffaa" }} }},
                            [2] = {{ ["bkg"] = {{ ["center_center"] = "0x00000066" }}, ["text"] = {{ ["color"] = "0xffffffaa" }} }}
                        }}
                    }}
                }}
            }}
        }},
        ["states"] = {{
            ["released"] = {{ [1] = {{ ["bkg"] = {{ ["center_center"] = "0x00000000" }} }} }}
        }}
    }},
    ["children"] = {{
{editbox("NavText",0,NAV_Y,W,NAV_H,multiline=True)}{panel("MenuBox",PANEL_Y,PANEL_H,m)}{panel("SetBox",PANEL_Y,PANEL_H,s,visible=False)}{panel("Box",BOX_Y,BOX_H,b)}    }}
}}
'''
import sys
open(sys.argv[1],"w").write(out)
print("WIN_H",WIN_H)
