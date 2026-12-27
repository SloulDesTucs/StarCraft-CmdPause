using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Windows.Forms;

internal sealed class BattlecruiserSchematic : Control
{
    public BattlecruiserSchematic() {
        SetStyle(ControlStyles.UserPaint|ControlStyles.AllPaintingInWmPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.ResizeRedraw,true);
        AccessibleName="Terran Battlecruiser structural schematic"; TabStop=false;
    }
    // Oblique projection: bow at left, stern at right; depth is real geometry.
    private static PointF P(float x,float y,float z) { return new PointF(36+x*.88f+y*.44f,61+y*.46f-x*.055f-z*.7f); }
    private static PointF[] Face(float z,params float[] xy) {
        var points=new PointF[xy.Length/2];
        for(int i=0;i<points.Length;i++)points[i]=P(xy[i*2],xy[i*2+1],z);
        return points;
    }
    private static void Plate(Graphics g,float bottom,float top,params float[] xy) {
        PointF[] upper=Face(top,xy), lower=Face(bottom,xy);
        using(var edge=new Pen(Color.FromArgb(91,179,190),.8f))
        using(var dim=new Pen(Color.FromArgb(44,96,119),.65f))
        using(var side=new SolidBrush(Color.FromArgb(13,32,49)))
        using(var surface=new SolidBrush(Color.FromArgb(18,43,61))) {
            for(int i=0;i<upper.Length;i++) {
                int j=(i+1)%upper.Length;
                var q=new PointF[]{upper[i],upper[j],lower[j],lower[i]};
                g.FillPolygon(side,q);g.DrawPolygon(dim,q);
            }
            g.FillPolygon(surface,upper);g.DrawPolygon(edge,upper);
        }
    }
    private static void Line(Graphics g,Pen p,float x,float y,float z,float xx,float yy,float zz) {g.DrawLine(p,P(x,y,z),P(xx,yy,zz));}
    private static void Engine(Graphics g,float x,float y,float z,float radius) {
        using(var edge=new Pen(Color.FromArgb(110,200,212),.85f))
        using(var glow=new Pen(Color.FromArgb(238,186,92),.9f))
        using(var dark=new SolidBrush(Color.FromArgb(6,22,38))) {
            PointF c=P(x,y,z);
            var ring=new RectangleF(c.X-radius*.45f,c.Y-radius,radius*.9f,radius*2);
            g.FillEllipse(dark,ring);g.DrawEllipse(edge,ring);
            ring.Inflate(-1.3f,-1.3f);g.DrawEllipse(glow,ring);
        }
    }
    protected override void OnPaint(PaintEventArgs e) {
        base.OnPaint(e);var g=e.Graphics;
        g.Clear(Color.FromArgb(10,25,47));g.SmoothingMode=SmoothingMode.AntiAlias;
        float scale=Math.Min(Width/320f,Height/106f);
        g.TranslateTransform((Width-320*scale)/2,(Height-106*scale)/2);g.ScaleTransform(scale,scale);
        using(var grid=new Pen(Color.FromArgb(22,43,62),.55f))
        using(var line=new Pen(Color.FromArgb(65,125,149),.65f))
        using(var cyan=new Pen(Color.FromArgb(103,201,211),.8f))
        using(var gold=new Pen(Color.FromArgb(220,176,92),.85f))
        using(var ink=new SolidBrush(Color.FromArgb(114,169,188)))
        using(var font=new Font("Consolas",6,FontStyle.Regular,GraphicsUnit.Pixel)) {
            for(int x=12;x<310;x+=14)g.DrawLine(grid,x,15,x,94);
            for(int y=18;y<94;y+=11)g.DrawLine(grid,12,y,310,y);
            g.DrawString("BC-01 / TERRAN CAPITAL SHIP",font,ink,12,3);
            // Far-side outrigger, pylon and armored nacelle.
            Plate(g,0,7,143,-21,173,-54,230,-54,249,-25,218,-13);
            Plate(g,4,14,129,-59,143,-66,241,-66,259,-59,249,-48,145,-48);
            Plate(g,14,19,164,-62,224,-62,235,-55,160,-52);
            for(int x=153;x<242;x+=15)Line(g,line,x,-65,14,x,-49,14);
            Line(g,gold,145,-61,15,234,-61,15);
            // Triple aft engines, their barrels and exhaust rings.
            for(int y=-21;y<=21;y+=21) {
                Plate(g,-2,12,227,y-8,271,y-8,280,y-4,280,y+5,270,y+9,227,y+9);
                for(int x=248;x<274;x+=7)Line(g,line,x,y-8,12,x,y+9,12);
                Engine(g,281,y,5,6);
            }
            // Thick rear hull and stepped bridge/superstructure.
            Plate(g,-8,12,133,-24,159,-37,225,-34,248,-21,251,22,224,35,159,37,133,24);
            Plate(g,12,21,153,-25,174,-31,221,-27,237,-17,237,18,217,28,173,29,153,21);
            Plate(g,21,29,175,-18,188,-22,220,-18,228,-10,224,11,210,18,184,16,173,7);
            Plate(g,29,32,189,-15,215,-12,219,-5,211,9,188,8,181,1);
            Line(g,gold,156,20,22,177,25,22);Line(g,gold,180,25,22,216,23,22);
            for(int x=180;x<220;x+=6)Line(g,line,x,-22,22,x+4,-20,22);
            for(int x=160;x<219;x+=9)Line(g,cyan,x,32,6,x+4,32,6);
            // Long narrow spine: separate armor sections over exposed rails.
            Plate(g,-4,7,49,-13,138,-17,153,-8,153,11,137,18,49,14);
            for(int x=63;x<139;x+=22) {
                Plate(g,7,16,x,-14,x+14,-14,x+19,-8,x+19,9,x+13,15,x,15);
                Plate(g,16,18,x+3,-10,x+12,-10,x+15,-6,x+13,9,x+3,10);
                Line(g,gold,x+3,12,17,x+12,12,17);
                for(int y=-7;y<10;y+=5)Line(g,line,x+18,y,8,x+18,y,13);
            }
            // Wide hammerhead bow, swept shoulders and raised armor islands.
            Plate(g,-10,10,4,-35,14,-47,41,-48,59,-34,62,-13,55,-6,55,9,62,16,59,35,41,48,14,47,4,35,-2,16,-2,-17);
            Plate(g,10,16,9,-33,18,-40,39,-40,50,-30,49,-17,17,-17,8,-22);
            Plate(g,10,16,9,33,18,40,39,40,50,30,49,17,17,17,8,22);
            Plate(g,10,20,9,-11,35,-12,47,-6,47,7,34,13,9,11,4,4,4,-5);
            Line(g,gold,13,-30,17,36,-34,17);Line(g,gold,13,30,17,36,34,17);
            for(int y=-36;y<=36;y+=9) {
                Line(g,line,5,y,-6,5,y,6);
                Line(g,cyan,8,y,2,12,y,2);
            }
            // Yamato aperture and bow weapon barrels.
            Engine(g,1,0,5,5);
            for(int y=-28;y<=28;y+=56) {
                Line(g,cyan,-5,y,7,3,y,7);Line(g,cyan,-5,y+3,7,3,y+3,7);
            }
            // Near-side pylon and long pod, with armor ribs and end caps.
            Plate(g,-3,5,145,20,171,54,226,56,247,27,215,15);
            Plate(g,1,12,131,50,146,45,247,46,260,56,247,66,143,66,130,59);
            Plate(g,12,18,160,49,226,49,238,57,223,63,157,62);
            for(int x=149;x<245;x+=13)Line(g,line,x,47,12,x,65,12);
            Line(g,gold,147,62,13,241,62,13);
            Plate(g,12,25,239,48,252,49,259,57,252,65,239,64);
            Engine(g,258,56,15,4);
            // Small bridge antenna and drafting registration marks.
            Line(g,cyan,194,-6,32,194,-6,41);
            Line(g,line,191,-6,39,197,-6,39);
            g.DrawLine(gold,8,48,8,60);g.DrawLine(gold,3,54,13,54);
            g.DrawString("ARMOR / PROPULSION / YAMATO",font,ink,174,98);
        }
    }
}
