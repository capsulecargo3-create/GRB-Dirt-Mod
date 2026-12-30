using System;
using System.Drawing;
using System.Windows.Forms;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Threading;
using System.Threading.Tasks;
using System.IO;
using System.Collections.Generic;
using System.Text;

public sealed class DirtPanel : Form {
    [DllImport("user32.dll",SetLastError=true)] static extern bool RegisterHotKey(IntPtr hwnd,int id,uint modifiers,uint vk);
    [DllImport("user32.dll")] static extern bool UnregisterHotKey(IntPtr hwnd,int id);
    const int OverlayHotkey=0x1746, SecondaryHotkey=0x1747;
    const int KeyF12=0x7B, KeyScroll=0x91;
    readonly NotifyIcon tray=new NotifyIcon();
    readonly System.Windows.Forms.Timer hotkeyPoll=new System.Windows.Forms.Timer();
    bool hotkeyRegistered=false,secondaryRegistered=false;
    bool exitRequested=false,wasF12=false,wasScroll=false;
    DateTime suppressUntil=DateTime.MinValue;
    static bool openOnStart=false;
    protected override void OnHandleCreated(EventArgs e){
        base.OnHandleCreated(e);
        hotkeyRegistered=RegisterHotKey(Handle,OverlayHotkey,0x4000,KeyF12);
        secondaryRegistered=RegisterHotKey(Handle,SecondaryHotkey,0x4000,KeyScroll);
        File.WriteAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"overlay-hotkey-status.txt"),"F12 registration: "+hotkeyRegistered+"; Scroll Lock registration: "+secondaryRegistered+"; single-key poll fallback enabled.");
    }
    protected override void OnHandleDestroyed(EventArgs e){
        if(hotkeyRegistered)UnregisterHotKey(Handle,OverlayHotkey);
        if(secondaryRegistered)UnregisterHotKey(Handle,SecondaryHotkey);
        hotkeyRegistered=secondaryRegistered=false;base.OnHandleDestroyed(e);
    }
    void ToggleOverlay(){
        if(busy||DateTime.UtcNow<suppressUntil||Held(0x10)||Held(0x11)||Held(0x12))return;
        if(Visible && ActiveForm==this){suppressUntil=DateTime.UtcNow.AddMilliseconds(700);Hide();return;}
        using(Process game=FindGame()){
            if(game!=null && GameIsForeground(game.Id)){suppressUntil=DateTime.UtcNow.AddMilliseconds(700);ShowOverGame(game);}
        }
    }
    protected override void WndProc(ref Message m){
        if(m.Msg==0x0312){int id=m.WParam.ToInt32();int key=(int)((m.LParam.ToInt64()>>16)&0xFFFF);if((id==OverlayHotkey && key==KeyF12)||(id==SecondaryHotkey && key==KeyScroll)){ToggleOverlay();return;}}
        base.WndProc(ref m);
    }
    void PollHotkey(){
        bool f=Held(KeyF12),sc=Held(KeyScroll);bool rising=(f&&!wasF12)||(sc&&!wasScroll);wasF12=f;wasScroll=sc;
        if(rising)ToggleOverlay();
    }
    void ShowOverGame(Process game){
        Rectangle area=game!=null?Screen.FromHandle(game.MainWindowHandle).WorkingArea:Screen.PrimaryScreen.WorkingArea;
        Location=new Point(area.Left+(area.Width-Width)/2,area.Top+(area.Height-Height)/2);
        TopMost=true;pin.Checked=true;Show();Activate();BringToFront();
        status.Text="Choose settings, then Apply to return to the game.";
    }

    static readonly Color Bg=Color.FromArgb(20,25,31), Surface=Color.FromArgb(32,39,47), TextColor=Color.FromArgb(230,235,237), Muted=Color.FromArgb(155,169,176), Accent=Color.FromArgb(151,192,143);
    readonly TrackBar soil=new TrackBar(), wet=new TrackBar();
    readonly Label soilValue=new Label(), wetValue=new Label(), status=new Label();
    readonly CheckBox enabled=new CheckBox(), pin=new CheckBox();
    readonly CheckBox[] gear=new CheckBox[8];
    readonly Button apply=new Button(), reset=new Button();
    readonly string[] slots={"Boots","Gloves","Chest / jacket","Pants","Headwear","Vest / backpack","Belt","Night vision"};
    bool busy=false;
    static readonly string AppDir=AppDomain.CurrentDomain.BaseDirectory;
    static readonly string GameDir=LoadGameDir();
    static string LoadGameDir(){
        string file=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"game-path.txt");
        try { if(File.Exists(file)){string p=Path.GetFullPath(File.ReadAllText(file).Trim());if(Directory.Exists(p))return p.TrimEnd(Path.DirectorySeparatorChar);}}catch{}
        return @"C:\Program Files (x86)\Ubisoft\Ubisoft Game Launcher\games\Ghost Recon Breakpoint";
    }
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd,out uint pid);
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr hwnd);
    [DllImport("user32.dll")] static extern short GetAsyncKeyState(int vk);
    [DllImport("user32.dll",SetLastError=true)] static extern uint SendInput(uint n,INPUT[] p,int size);
    [StructLayout(LayoutKind.Sequential)] struct MOUSEINPUT {public int dx,dy;public uint mouseData,dwFlags,time;public UIntPtr extra;}
    [StructLayout(LayoutKind.Sequential)] struct KEYBDINPUT {public ushort vk,scan;public uint flags,time;public UIntPtr extra;}
    [StructLayout(LayoutKind.Sequential)] struct HARDWAREINPUT {public uint msg;public ushort low,high;}
    [StructLayout(LayoutKind.Explicit)] struct INUNION {[FieldOffset(0)]public MOUSEINPUT mouse;[FieldOffset(0)]public KEYBDINPUT key;[FieldOffset(0)]public HARDWAREINPUT hw;}
    [StructLayout(LayoutKind.Sequential)] struct INPUT {public uint type;public INUNION data;}
    const ushort Ctrl=0xA2,Alt=0xA4,Shift=0xA0;
    const uint KeyReleaseFlag=2;
    static INPUT Key(ushort vk,bool release){return new INPUT{type=1,data=new INUNION{key=new KEYBDINPUT{vk=vk,flags=release?KeyReleaseFlag:0}}};}
    static void Send(params INPUT[] inputs){if(SendInput((uint)inputs.Length,inputs,Marshal.SizeOf(typeof(INPUT)))!=(uint)inputs.Length)throw new InvalidOperationException("Windows rejected the control input.");}
    static bool Held(int vk){return (GetAsyncKeyState(vk)&0x8000)!=0;}
    static bool GameIsForeground(int pid){uint current;GetWindowThreadProcessId(GetForegroundWindow(),out current);return current==(uint)pid;}
    static Process FindGame(){
        foreach(Process p in Process.GetProcesses()){
            try {
                if(!p.ProcessName.StartsWith("GRB",StringComparison.OrdinalIgnoreCase)||p.MainWindowHandle==IntPtr.Zero){p.Dispose();continue;}
                string exe=p.MainModule.FileName;
                if(!exe.StartsWith(GameDir+@"\",StringComparison.OrdinalIgnoreCase)){p.Dispose();continue;}
                return p;
            }catch{p.Dispose();}
        }
        return null;
    }
    static void Press(int id,int pid){
        if(!GameIsForeground(pid))throw new InvalidOperationException("The game lost focus. Click Apply again.");
        for(int attempt=0;attempt<30&&(Held(0x10)||Held(0x11)||Held(0x12)||Held(0x5B)||Held(0x5C));attempt++){Thread.Sleep(50);if(!GameIsForeground(pid))throw new InvalidOperationException("The game lost focus.");}
        if(Held(0x10)||Held(0x11)||Held(0x12)||Held(0x5B)||Held(0x5C))throw new InvalidOperationException("Release Shift, Ctrl, Alt and Windows keys, then apply again.");
        ushort vk=(ushort)(0x7C+id%12);bool mods=id>=12;bool extra=id>=24;
        try {
            if(mods){Send(Key(Ctrl,false),Key(Alt,false));if(extra)Send(Key(Shift,false));Thread.Sleep(35);}
            Send(Key(vk,false));Thread.Sleep(110);
        } finally{
            try{Send(Key(vk,true));}finally{if(extra)Send(Key(Shift,true));if(mods)Send(Key(Alt,true),Key(Ctrl,true));}
        }
        Thread.Sleep(45);
    }
    static int[] Commands(bool on,int soilStep,int wetStep,bool[] gearState){
        if(soilStep<0||soilStep>4||wetStep<0||wetStep>4||gearState.Length!=8)throw new ArgumentOutOfRangeException();
        List<int> list=new List<int>();
        list.Add(2+soilStep);list.Add(7+wetStep);
        for(int i=0;i<8;i++)list.Add(12+i*2+(gearState[i]?1:0));
        list.Add(on?1:0);
        return list.ToArray();
    }
    Label MakeLabel(string text,int x,int y,int w,int h,Font font,Color fg){
        Label l=new Label{Text=text,Location=new Point(x,y),Size=new Size(w,h),Font=font,ForeColor=fg,BackColor=Color.Transparent,TextAlign=ContentAlignment.MiddleLeft};Controls.Add(l);return l;
    }
    void SetupCheck(CheckBox c,string text,int x,int y,int w,bool isChecked){
        c.Text=text;c.Location=new Point(x,y);c.Size=new Size(w,32);c.Font=new Font("Segoe UI",10);c.ForeColor=TextColor;c.BackColor=Bg;c.Checked=isChecked;c.FlatStyle=FlatStyle.Standard;Controls.Add(c);
    }
    void SetupSlider(TrackBar t,Label val,string title,int y,int initial){
        MakeLabel(title,24,y,255,24,new Font("Segoe UI",11,FontStyle.Bold),TextColor);
        val.Location=new Point(326,y);val.Size=new Size(82,23);val.TextAlign=ContentAlignment.MiddleRight;val.ForeColor=Accent;val.Font=new Font("Segoe UI",11,FontStyle.Bold);Controls.Add(val);
        t.Location=new Point(20,y+25);t.Size=new Size(392,43);t.Minimum=0;t.Maximum=4;t.TickFrequency=1;t.SmallChange=1;t.LargeChange=1;t.Value=initial;t.BackColor=Bg;Controls.Add(t);
        val.Text=(t.Value*25)+"%";t.ValueChanged+=(s,e)=>val.Text=(t.Value*25)+"%";
    }
    void SetupButton(Button b,string text,int x,int y,int w,int h,bool primary){
        b.Text=text;b.Location=new Point(x,y);b.Size=new Size(w,h);b.FlatStyle=FlatStyle.Flat;b.FlatAppearance.BorderSize=0;b.BackColor=primary?Accent:Surface;b.ForeColor=primary?Bg:TextColor;b.Font=new Font("Segoe UI",10,FontStyle.Bold);Controls.Add(b);
    }
    public DirtPanel(){
        Text="Dirt Mod | In-game Overlay";ClientSize=new Size(440,582);FormBorderStyle=FormBorderStyle.FixedSingle;MaximizeBox=false;StartPosition=FormStartPosition.Manual;
        BackColor=Bg;ForeColor=TextColor;Font=new Font("Segoe UI",10);AutoScaleMode=AutoScaleMode.Dpi;TopMost=true;
        var screens=Screen.AllScreens;Rectangle area=screens.Length>1?screens[1].WorkingArea:Screen.PrimaryScreen.WorkingArea;Location=new Point(area.Right-ClientSize.Width-32,area.Top+60);
        MakeLabel("DIRT MOD",24,14,330,36,new Font("Segoe UI",20,FontStyle.Bold),TextColor);
        MakeLabel("v1.6  /  OVERLAY TEST",25,49,386,24,new Font("Segoe UI",9,FontStyle.Bold),Accent);
        SetupCheck(enabled,"Enable clothing weathering",24,82,390,true);
        SetupSlider(soil,soilValue,"Mud / snow intensity",122,2);
        SetupSlider(wet,wetValue,"Wetness intensity",192,4);
        MakeLabel("CLOTHING SLOTS",24,268,392,26,new Font("Segoe UI",10,FontStyle.Bold),Accent);
        for(int i=0;i<8;i++){gear[i]=new CheckBox();SetupCheck(gear[i],slots[i],24+(i%2)*196,296+(i/2)*32,188,true);}
        MakeLabel("Slot toggles cover mapped native and modded meshes.",24,429,390,21,new Font("Segoe UI",8),Muted);
        SetupButton(apply,"Apply to game",24,457,250,42,true);SetupButton(reset,"Defaults",285,457,126,42,false);
        SetupCheck(pin,"Keep panel on top",24,505,220,true);pin.CheckedChanged+=(s,e)=>TopMost=pin.Checked;
        status.Location=new Point(24,542);status.Size=new Size(392,33);status.ForeColor=Muted;status.Text="Choose your settings, then click Apply.";status.Font=new Font("Segoe UI",9);Controls.Add(status);
        reset.Click+=(s,e)=>{enabled.Checked=true;soil.Value=2;wet.Value=4;foreach(CheckBox c in gear)c.Checked=true;status.Text="Defaults selected. Click Apply to send.";};
        apply.Click+=async(s,e)=>await Apply();
        FormClosing+=(s,e)=>{if(busy){e.Cancel=true;exitRequested=false;status.Text="Wait for the current command batch.";return;}if(e.CloseReason==CloseReason.UserClosing&&!exitRequested){e.Cancel=true;Hide();}};
        tray.Icon=SystemIcons.Application;tray.Text="Dirt Mod overlay (F12 or Scroll Lock)";
        var menu=new ContextMenuStrip();menu.Items.Add("Show Dirt Mod",null,(s,e)=>{using(Process game=FindGame()){ShowOverGame(game);}});
        menu.Items.Add("Exit overlay",null,(s,e)=>{exitRequested=true;Close();});tray.ContextMenuStrip=menu;
        tray.DoubleClick+=(s,e)=>{using(Process game=FindGame()){ShowOverGame(game);}};
        Shown+=(s,e)=>{tray.Visible=true;hotkeyPoll.Interval=35;hotkeyPoll.Tick+=(sender,args)=>PollHotkey();hotkeyPoll.Start();if(openOnStart){using(Process game=FindGame()){ShowOverGame(game);}}else{BeginInvoke(new Action(()=>Hide()));}};
        FormClosed+=(s,e)=>{hotkeyPoll.Stop();hotkeyPoll.Dispose();tray.Visible=false;tray.Dispose();menu.Dispose();};
        KeyPreview=true;KeyDown+=(s,e)=>{if(e.KeyCode==Keys.Escape&&!busy){Hide();e.SuppressKeyPress=true;}};
    }
    async Task Apply(){
        if(busy)return;
        Process p=FindGame();
        if(p==null){status.Text="Breakpoint is not running in the expected folder.";return;}
        bool[] g=new bool[8];for(int i=0;i<8;i++)g[i]=gear[i].Checked;
        int[] ids=Commands(enabled.Checked,soil.Value,wet.Value,g);
        busy=true;apply.Enabled=false;reset.Enabled=false;status.Text="Sending settings to Breakpoint...";
        try{
            // User explicitly clicked Apply. Only focus the verified game window.
            Hide();
            if(!GameIsForeground(p.Id))SetForegroundWindow(p.MainWindowHandle);
            await Task.Delay(200);
            if(!GameIsForeground(p.Id))throw new InvalidOperationException("Could not focus Breakpoint. Run borderless or use the second monitor.");
            await Task.Run(()=>{foreach(int id in ids)Press(id,p.Id);});
            status.Text="Commands sent. Check the result in game.";
        }catch(Exception e){status.Text=e.Message;tray.BalloonTipTitle="Dirt Mod settings not fully applied";tray.BalloonTipText=e.Message;tray.ShowBalloonTip(2500);}
        finally{p.Dispose();suppressUntil=DateTime.UtcNow.AddMilliseconds(500);busy=false;apply.Enabled=true;reset.Enabled=true;}
    }
    [STAThread] public static void Main(string[] args){
        if(args.Length>0&&args[0]=="--self-test"){
            bool[] on={true,true,true,true,true,true,true,true};bool[] off={false,false,false,false,false,false,false,false};
            int[] a=Commands(true,2,4,on),b=Commands(false,0,0,off);
            int[] ea={4,11,13,15,17,19,21,23,25,27,1},eb={2,7,12,14,16,18,20,22,24,26,0};
            for(int i=0;i<11;i++){if(a[i]!=ea[i]||b[i]!=eb[i])Environment.Exit(2);}
            if(Marshal.SizeOf(typeof(INPUT))!=(IntPtr.Size==8?40:28))Environment.Exit(3);
            File.WriteAllText(Path.Combine(AppDir,"self-test.txt"),"PASS: 28 absolute commands mapped; SendInput layout valid. No input sent.");
            return;
        }
        openOnStart=Array.IndexOf(args,"--show")>=0;Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new DirtPanel());
    }
}
