/* Ribera. Un único plano inferior. Colores en el orden de bytes de VLC RGBA. */
#define MARFIL 0xfff5df
#define ORO 0xf5c578
#define RIO 0x061517
#define LIBRO "P052"
#define PALO "Nimbus Sans"
static void tinta(cairo_t *c,int col,double alpha){
 cairo_set_source_rgba(c,(col&255)/255.,(col>>8&255)/255.,(col>>16&255)/255.,alpha);
}
static void bloque(cairo_t *c,double x,double y,double w,double h,int col,double alpha){
 tinta(c,col,alpha);cairo_rectangle(c,x,y,w,h);cairo_fill(c);
}
static double letras(cairo_t *c,const char *s,double x,double y,double pts,int col,
 const char *face,int bold,int align,double limit){
 cairo_select_font_face(c,face,CAIRO_FONT_SLANT_NORMAL,bold?CAIRO_FONT_WEIGHT_BOLD:CAIRO_FONT_WEIGHT_NORMAL);
 cairo_text_extents_t e;
 for(int i=0;i<4;i++){
  cairo_set_font_size(c,pts);cairo_text_extents(c,s,&e);
  if(e.width<=limit)break;
  pts*=limit/(e.width+1);
 }
 double left=x-e.x_bearing-e.width*align/2;
 tinta(c,col,1);cairo_move_to(c,left,y);cairo_show_text(c,s);
 return pts;
}
static void reloj(char *s,int n){
 if(n>=3600)snprintf(s,32,"%d:%02d:%02d",n/3600,n/60%60,n%60);
 else snprintf(s,32,"%02d:%02d",n/60,n%60);
}
static void restante(char *s,int n){
 int h=n/3600,m=n/60%60;
 if(n<=0)snprintf(s,64,"Fin");
 else if(h&&m)snprintf(s,64,"Faltan %d h %d min",h,m);
 else {
  int num=h?h:m?m:n;
  snprintf(s,64,"%s %d %s",num==1?"Falta":"Faltan",num,h?"h":m?"min":"s");
 }
}
static void parlante(cairo_t *c,int x,int y){
 cairo_save(c);cairo_translate(c,x,y);tinta(c,MARFIL,1);
 cairo_move_to(c,0,-6);cairo_line_to(c,7,-6);cairo_line_to(c,18,-15);cairo_line_to(c,18,15);
 cairo_line_to(c,7,6);cairo_line_to(c,0,6);cairo_close_path(c);cairo_fill(c);
 cairo_set_line_width(c,3);
 for(int i=0;i<2;i++){cairo_arc(c,18,0,10+i*8,-.9,.9);cairo_stroke(c);}
 cairo_restore(c);
}
static void hoja(cairo_t *c,double x,double y){
 cairo_save(c);cairo_translate(c,x,y);cairo_scale(c,1.08,1.08);
 tinta(c,ORO,1);cairo_arc(c,0,0,8,0,2*M_PI);cairo_fill(c);
 cairo_move_to(c,-1,0);cairo_curve_to(c,-17,-6,-14,-17,-24,-25);
 cairo_curve_to(c,-7,-25,0,-18,-1,-4);cairo_curve_to(c,0,-23,13,-21,24,-31);
 cairo_curve_to(c,23,-11,15,-8,5,-5);cairo_line_to(c,1,0);cairo_close_path(c);
 cairo_fill_preserve(c);tinta(c,0x302514,1);cairo_set_line_width(c,1);cairo_stroke(c);
 tinta(c,MARFIL,1);cairo_set_line_width(c,2.4);cairo_move_to(c,-14,-19);
 cairo_line_to(c,0,-2);cairo_line_to(c,16,-21);cairo_move_to(c,0,-3);cairo_line_to(c,0,15);
 cairo_stroke(c);cairo_restore(c);
}
static void icono(cairo_t *c,const char *mode,double x,double y){
 cairo_save(c);cairo_translate(c,x,y);tinta(c,ORO,1);
 if(!strcmp(mode,"Pausa")){
  bloque(c,0,-23,8,28,ORO,1);bloque(c,15,-23,8,28,ORO,1);
 }else if(!strcmp(mode,"Reproduciendo")){
  cairo_move_to(c,0,-24);cairo_line_to(c,25,-10);cairo_line_to(c,0,5);cairo_fill(c);
 }else if(!strcmp(mode,"Información")){
  cairo_arc(c,11,-21,3.5,0,2*M_PI);cairo_fill(c);bloque(c,8,-13,6,17,ORO,1);
 }else{
  cairo_set_line_width(c,4);
  for(int i=-1;i<=1;i+=2){
   cairo_move_to(c,11+i*8,-18);cairo_line_to(c,11+i*17,-10);cairo_line_to(c,11+i*8,-2);
  }
  cairo_stroke(c);
 }
 cairo_restore(c);
}
typedef struct {
 cairo_surface_t *fondo;
 int w,h,vw,vh,mini;
 double ancho;
 char titulo[768];
 double cuerpo;
} Ribera;
static void limpiar_ribera(Ribera *r){
 if(r->fondo)cairo_surface_destroy(r->fondo);
 r->fondo=NULL;
}
static cairo_t *lienzo(Ribera *r,cairo_surface_t *sf){
 cairo_t *c=cairo_create(sf);
 double w=r->mini?650:r->ancho,h=r->mini?220:425;
 cairo_scale(c,r->w/w,r->h/h);
 cairo_font_options_t *opt=cairo_font_options_create();
 cairo_font_options_set_hint_metrics(opt,CAIRO_HINT_METRICS_OFF);
 cairo_font_options_set_hint_style(opt,CAIRO_HINT_STYLE_SLIGHT);
 cairo_set_font_options(c,opt);cairo_font_options_destroy(opt);
 return c;
}
static void preparar_ribera(Ribera *r,const char *title,int mini){
 if(r->fondo&&mini==r->mini&&!strcmp(title,r->titulo))return;
 limpiar_ribera(r);
 r->mini=mini;
 snprintf(r->titulo,sizeof r->titulo,"%s",title);
 /* width y height son los del aviso de cambio. Permiten compensar el aspecto del píxel. */
 r->ancho=round(920.*srcw/width);
 double scale=fmin(1.,fmin(1120./srcw,sqrt(307200./(srcw*height*1.25))));
 r->vw=round(srcw*scale);r->vh=round(srch*scale);
 r->w=mini?round(r->vw*650./r->ancho):r->vw;
 r->h=round((mini?220.:425.)*height/340.*scale);
 r->fondo=cairo_image_surface_create(CAIRO_FORMAT_ARGB32,r->w,r->h);
 cairo_t *c=lienzo(r,r->fondo);
 double w=r->ancho,m=round(w*.06146);
 if(mini){
  bloque(c,8,8,540,114,0x081619,.94);parlante(c,48,65);
 }else{
  cairo_pattern_t *g=cairo_pattern_create_linear(0,0,0,425);
  double stops[]={0,.34,1},alphas[]={0,.757,.97};
  for(int i=0;i<3;i++)cairo_pattern_add_color_stop_rgba(g,stops[i],.090,.082,.024,alphas[i]);
  cairo_set_source(c,g);cairo_paint(c);cairo_pattern_destroy(g);
  parlante(c,w-m-148,125);
  char tmp[768];snprintf(tmp,sizeof tmp,"%s",title);
  char *sep=strstr(tmp," · ");
  if(sep){
   *sep=0;
   r->cuerpo=letras(c,sep+4,m,222,77,MARFIL,LIBRO,0,0,(w-2*m)*.655);
   letras(c,tmp,w-m,214,32,MARFIL,LIBRO,0,2,(w-2*m)*.31);
  }else r->cuerpo=letras(c,title,m,222,77,MARFIL,LIBRO,0,0,w-2*m);
  bloque(c,m,276,w-2*m,4,MARFIL,.44);
 }
 cairo_destroy(c);cairo_surface_flush(r->fondo);
}
static cairo_surface_t *dibujar_ribera(Ribera *r,int pos,int total,int vol,const char *mode,const char *title,int origin){
 preparar_ribera(r,title,!strcmp(mode,"Volumen"));
 cairo_surface_t *sf=cairo_image_surface_create(CAIRO_FORMAT_ARGB32,r->w,r->h);
 cairo_t *c=lienzo(r,sf);
 cairo_save(c);cairo_identity_matrix(c);cairo_set_source_surface(c,r->fondo,0,0);
 cairo_set_operator(c,CAIRO_OPERATOR_SOURCE);cairo_paint(c);cairo_restore(c);
 char v[20];snprintf(v,sizeof v,"%d%%",vol);
 if(r->mini){
  for(int i=0;i<20;i++)bloque(c,118+15*i,49,10,32,ORO,i*5<vol?1:.22);
  letras(c,v,513,77,34,MARFIL,PALO,1,2,98);
 }else{
  double w=r->ancho,m=round(w*.06146),bar=w-2*m;
  const char *label=!strcmp(mode,"Pausa")?"P A U S A":!strcmp(mode,"Información")?"INFORMACIÓN":!strcmp(mode,"Reproduciendo")?"REPRODUCIENDO":mode;
  icono(c,mode,m+3,135);
  letras(c,label,m+46,136,29,ORO,PALO,1,0,bar-275);
  letras(c,v,w-m,137,33,MARFIL,PALO,0,2,98);
  int end=total>0?total:1;
  double len=bar*fmin(1.,fmax(0.,(double)pos/end));
  bloque(c,m,275,len,6,ORO,1);
  if(origin>=0&&origin<=total)bloque(c,m+bar*origin/end-2,266,4,24,MARFIL,1);
  hoja(c,m+len,278);
  char a[32],b[32],left[64];reloj(a,pos);reloj(b,total);restante(left,total-pos);
  letras(c,a,m,341,38,MARFIL,PALO,0,0,bar*.25);
  letras(c,b,w-m,341,38,MARFIL,PALO,0,2,bar*.25);
  letras(c,left,w/2,338,33,MARFIL,LIBRO,0,1,bar*.45);
 }
 cairo_destroy(c);cairo_surface_flush(sf);
 return sf;
}
