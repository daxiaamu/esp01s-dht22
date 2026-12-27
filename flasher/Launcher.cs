using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using System.Windows.Forms;
using System.Threading;
using System.Security.Cryptography;
using System.Collections.Generic;

class SensorFlash : Form {
    static readonly string Root=AppDomain.CurrentDomain.BaseDirectory;
    static readonly string Bin=Path.Combine(Root,"runtime");
    static readonly string Data=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"esp01s-dht22");
    static readonly Color Ink=Color.FromArgb(20,51,54), Teal=Color.FromArgb(0,110,102);
    ComboBox ports=new ComboBox();
    ProgressBar bar=new ProgressBar();
    Label state;
    Button scan, flash, driver, folder;
    bool busy=false, finished=false;
    string record=Data;
    static string Digest(string file) {
        using(var sha=SHA256.Create())using(var f=File.OpenRead(file))
            return BitConverter.ToString(sha.ComputeHash(f)).Replace("-","");
    }
    static string DriverPath() {
        string file=Path.Combine(Root,"drivers","CH341SER.EXE");
        if(Digest(file)!="458C37BDAFBE4CE3CD0BAF728C232B4B765B36D7463956E9B94CDF099212CAD1")
            throw new Exception("驱动文件校验未通过。请重新解压完整发布包。");
        return file;
    }
    static int Worker(string args, Action<string> handler) {
        var info=new ProcessStartInfo(Path.Combine(Bin,"python.exe"),"-B -X utf8 worker.py "+args);
        info.WorkingDirectory=Bin;
        info.UseShellExecute=false; info.CreateNoWindow=true;
        info.RedirectStandardOutput=true;info.StandardOutputEncoding=Encoding.UTF8;
        using(var proc=Process.Start(info)){
            string line;while((line=proc.StandardOutput.ReadLine())!=null)handler(line);
            proc.WaitForExit();return proc.ExitCode;
        }
    }
    Label Line(string t,int y,int h,float font,bool strong) {
        var l=new Label{Text=t,Location=new Point(28,y),Size=new Size(438,h),ForeColor=Ink,
            Font=new Font("Microsoft YaHei UI",font,strong?FontStyle.Bold:FontStyle.Regular),
            UseMnemonic=false,TextAlign=ContentAlignment.MiddleLeft};
        Controls.Add(l);return l;
    }
    Button Btn(string title,int x,int y,int w,int h,bool primary) {
        var b=new Button{Text=title,Location=new Point(x,y),Size=new Size(w,h),FlatStyle=FlatStyle.Flat,
          Font=new Font("Microsoft YaHei UI",primary?11:9.5f,FontStyle.Bold),ForeColor=primary?Color.White:Teal,
          BackColor=primary?Teal:Color.White,Cursor=Cursors.Hand};
        b.FlatAppearance.BorderSize=primary?0:1;b.FlatAppearance.BorderColor=Color.FromArgb(199,216,214);
        Controls.Add(b);return b;
    }
    SensorFlash(bool preview=false) {
        Text="温湿度传感器 · 固件刷写 v1.0.3"; FormBorderStyle=FormBorderStyle.FixedSingle;
        MaximizeBox=false;StartPosition=FormStartPosition.CenterScreen;
        Font=new Font("Microsoft YaHei UI",10); BackColor=Color.FromArgb(244,248,247);
        ClientSize=new Size(494,501);
        Line("ESP-01S   /   DHT22                                     1 MB · DOUT",18,25,10,true).ForeColor=Teal;
        Line("温湿度传感器刷写工具",49,42,19,true);
        Line("断电装入 ESP-01S，切到下载模式后接入电脑。\n每次刷写都会清空设备数据，完成后需重新配网。",100,54,10,false);
        Line("选择下载器",168,24,10,true);
        ports.DropDownStyle=ComboBoxStyle.DropDownList; ports.Font=new Font("Microsoft YaHei UI",12);
        ports.SetBounds(28,200,338,35); Controls.Add(ports);
        scan=Btn("刷新",377,199,89,34,false);
        state=Line("正在查找下载器…",245,54,10,false);
        bar.SetBounds(28,306,438,9); Controls.Add(bar);
        flash=Btn("备份并刷入",28,338,438,51,true);
        flash.EnabledChanged+=delegate{flash.BackColor=flash.Enabled?Teal:Color.FromArgb(216,228,226);};driver=Btn("安装 CH340 / CH341 驱动",28,403,231,41,false);
        folder=Btn("打开设备资料",270,403,196,41,false);
        Line("设备资料含配网二维码、密码和备份，请勿外传。",453,26,9,false).ForeColor=Color.FromArgb(86,110,108);
        ports.SelectedIndexChanged+=delegate{flash.Enabled=!busy&&ports.SelectedIndex>=0;};
        scan.Click+=delegate{Scan();};if(!preview)Shown+=delegate{Scan();};
        flash.Click+=delegate{
            if(busy||ports.SelectedIndex<0)return;
            string port=ports.Text.Split(' ')[0];
            if(!Regex.IsMatch(port,@"^COM\d+$"))return;
            if(MessageBox.Show("目标为 "+port+" 上的 ESP8266EX（1 MB）。\n\n备份校验通过后，将擦除整片 Flash，包括旧固件、Wi-Fi 设置和其他设备数据，再写入新固件。\n\n电脑上的设备资料会保留。完成后需要重新配网。\n确认继续吗？","确认全片擦除并刷写",MessageBoxButtons.OKCancel,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)!=DialogResult.OK)return;
            finished=false;bar.Value=0;SetBusy(true);state.Text="正在准备…";
            ThreadPool.QueueUserWorkItem(delegate {
                try {
                    Worker("write "+port,delegate(string line){
                        Invoke((Action)delegate{
                            string[] a=line.Split('|');
                            if(a.Length>=3&&a[0]=="STEP"){bar.Value=int.Parse(a[1]);state.Text=a[2];}
                            if(a.Length>=3&&a[0]=="DONE"&&Regex.IsMatch(a[2],"^[0-9a-f]{12}$")){
                                record=Path.Combine(Data,a[2]);bar.Value=100;finished=true;
                                state.Text="刷写校验通过　"+a[1]+"\n断电移回底板再供电，手机连接上方免密热点配网。";
                            }
                            if(a.Length>=2&&a[0]=="ERROR"){finished=true;state.Text=a[1];}
                        });
                    });
                    Invoke((Action)delegate{if(!finished)state.Text="刷写进程退出，未确认成功。请检查下载器和运行文件。";SetBusy(false);});
                }catch(Exception e){Fail(e.Message);}
            });
        };
        driver.Click+=delegate{
            if(busy)return;
            try{
                string installer=DriverPath();
                var pi=new ProcessStartInfo(installer);
                pi.WorkingDirectory=Path.GetDirectoryName(installer);
                pi.UseShellExecute=true;pi.Verb="runas";
                using(var proc=Process.Start(pi)){
                    if(proc==null)throw new Exception("无法启动原厂驱动安装程序。");
                    proc.WaitForExit();
                    if(proc.ExitCode==3010){state.Text="驱动已添加，请重启 Windows 后再试。";return;}
                }
                Scan();
            }catch(Exception e){state.Text=e.Message;}
        };
        folder.Click+=delegate{try{Directory.CreateDirectory(record);Process.Start(new ProcessStartInfo(record){UseShellExecute=true});}catch(Exception e){state.Text=e.Message;}};
        FormClosing+=delegate(object sender,FormClosingEventArgs e){if(busy)e.Cancel=true;};
        AutoScaleDimensions=new SizeF(96,96);AutoScaleMode=AutoScaleMode.Dpi;
    }
    void SetBusy(bool flag){
        busy=flag;scan.Enabled=ports.Enabled=driver.Enabled=folder.Enabled=!flag;
        flash.Enabled=!flag&&ports.SelectedIndex>=0;
    }
    void Fail(string text){Invoke((Action)delegate{SetBusy(false);state.Text=text;});}
    void Scan(){
        if(busy)return;
        SetBusy(true);ports.Items.Clear();bar.Value=0;record=Data;state.Text="正在查找 USB 下载器…";
        ThreadPool.QueueUserWorkItem(delegate{
            try{
                var options=new List<string>();
                int exit=Worker("ports",delegate(string l){
                    string[] a=l.Split('|');if(a.Length==3&&a[0]=="PORT")options.Add(a[1]+"    "+a[2]);
                });
                Invoke((Action)delegate{
                    foreach(string opt in options)ports.Items.Add(opt);
                    if(options.Count==1)ports.SelectedIndex=0;
                    state.Text=exit!=0?"运行文件不完整，请先解压整个 ZIP。":
                      options.Count==0?"未找到兼容下载器。插入后点「刷新」。\nCH340 / CH341 用户可在下方安装驱动。":
                      options.Count==1?"已选择唯一的下载器，请确认串口。\n备份校验通过后，将全片擦除再写入。":"发现多个下载器，请核对并选择目标串口。";
                    SetBusy(false);
                });
            }catch(Exception e){Fail(e.Message);}
        });
    }
    [STAThread] static int Main(string[] args){
        Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
        if(args.Length==2&&args[0]=="--preview"){
            using(var form=new SensorFlash(true)){ form.ShowInTaskbar=false; form.Opacity=0; form.Show(); Application.DoEvents();
                form.state.Text="未找到兼容下载器。插入后点「刷新」。\nCH340 / CH341 用户可在下方安装驱动。";
                form.flash.Enabled=false;
                using(var bmp=new Bitmap(form.Width,form.Height)){
                    form.DrawToBitmap(bmp,new Rectangle(Point.Empty,form.Size));
                    bmp.Save(args[1],System.Drawing.Imaging.ImageFormat.Png);
                }
            }
            return 0;
        }
        if(args.Length==1&&args[0]=="--check"){
            try{
                DriverPath();bool ok=false;
                int exit=Worker("check",delegate(string s){if(s=="OK|template")ok=true;});
                return exit==0&&ok?0:1;
            }catch{return 2;}
        }
        bool first;
        using(var m=new Mutex(true,"Local\\Esp01sDht22Installer",out first)){
            if(!first){MessageBox.Show("刷写工具已经启动。");return 1;}
            Application.Run(new SensorFlash());return 0;
        }
    }
}
