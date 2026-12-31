/* Panel sobre el video. Se dibuja únicamente cuando cambia el estado. */
static void texto(cairo_t *c,const char *s,int x,int y,int size,int limit,int right){
 cairo_select_font_face(c,"DejaVu Sans",0,CAIRO_FONT_WEIGHT_BOLD);
 cairo_text_extents_t e;
 do{cairo_set_font_size(c,size--);cairo_text_extents(c,s,&e);}while(e.width>limit&&size>9);
 cairo_move_to(c,x-(right?e.width:0)-e.x_bearing,y);cairo_show_text(c,s);
}
static void tiempo(char *out,int s){
 if(s>=3600)snprintf(out,24,"%d:%02d:%02d",s/3600,s/60%60,s%60);
 else snprintf(out,24,"%d:%02d",s/60,s%60);
}
static cairo_surface_t *barra(int pos,int total,int vol,const char *mode,const char *title){
 cairo_surface_t *sf=cairo_image_surface_create(CAIRO_FORMAT_ARGB32,width,height);
 cairo_t *c=cairo_create(sf);
 cairo_scale(c,width/(double)W,height/(double)H);
 int mini=!strcmp(mode,"Volumen");
 int x=mini?388:12, y=mini?114:16;
 box(c,x,y,724-x,216-y,20);
 cairo_set_source_rgba(c,.035,.069,.12,.94);cairo_fill_preserve(c);
 cairo_set_line_width(c,2);cairo_set_source_rgb(c,.40,.76,.78);cairo_stroke(c);
 char v[40],a[24],b[24],left[50],remain[24];
 snprintf(v,sizeof v,"Volumen  %d %%",vol);
 cairo_set_source_rgb(c,.55,.93,.87);
 if(mini)texto(c,v,x+27,157,25,260,0);
 else {
  texto(c,mode,42,58,22,470,0);
  texto(c,v,693,58,20,177,1);
  cairo_set_source_rgb(c,1,.99,.96);texto(c,title,42,105,32,652,0);
  tiempo(a,pos);tiempo(b,total);tiempo(remain,total-pos);
  snprintf(left,sizeof left,"Faltan %s",remain);
  texto(c,a,42,185,23,145,0);texto(c,b,693,185,23,145,1);
  cairo_set_source_rgb(c,.74,.85,.91);
  cairo_set_font_size(c,21);
  cairo_text_extents_t e;cairo_text_extents(c,left,&e);
  cairo_move_to(c,(736-e.width)/2,185);cairo_show_text(c,left);
 }
 int bx=mini?415:42,by=mini?181:135,bw=mini?280:652;
 double ratio=mini?vol/100.0:pos/(double)(total?total:1);
 int len=round(bw*fmax(0,fmin(1,ratio)));
 box(c,bx,by-5,bw,10,5);cairo_set_source_rgb(c,.19,.29,.39);cairo_fill(c);
 cairo_set_source_rgb(c,1,.75,.29);
 if(len){box(c,bx,by-5,len,10,fmin(5,len/2.));cairo_fill(c);}
 cairo_arc(c,bx+len,by,9,0,2*M_PI);cairo_fill(c);
 cairo_destroy(c);cairo_surface_flush(sf);
 return sf;
}
