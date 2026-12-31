B='https://cuey.live/'
names=['Poor','Not great','OK','Good','Excellent']
st=''.join(f'<td class="c" style="padding:0 3px"><a class="s" href="{B}rate/#t={{{{T}}}}&amp;s={i+1}" title="{n}" aria-label="{i+1} of 5, {n}" style="display:block;width:50px;height:50px;line-height:49px;border-radius:14px;background:#1d2013;border:1px solid #5d7410;color:#C8FF00;font-size:29px;text-align:center;text-decoration:none">&#9733;&#xFE0E;</a></td>' for i,n in enumerate(names))
T='role="presentation" cellpadding="0" cellspacing="0" border="0"'
H=f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="dark"><title>How did it go with Cuey?</title><style>@media(min-width:560px){{.w{{padding:32px 0!important}}.p{{padding-left:44px!important;padding-right:44px!important}}.k{{padding-left:28px!important;padding-right:28px!important}}.c{{padding:0 5px!important}}.s{{width:64px!important;height:64px!important;line-height:62px!important;font-size:36px!important}}}}</style></head><body style="margin:0;padding:0;background:#e4e4ea">
<div style="display:none;max-height:0;overflow:hidden">A short question from Avi. One tap is enough.</div>
<table {T} width="100%" bgcolor="#e4e4ea"><tr><td class="w" align="center" style="padding:0">
<table {T} width="100%" bgcolor="#0c0c0f" style="max-width:600px;background:#0c0c0f;border-radius:22px;overflow:hidden;font-family:Poppins,Helvetica,Arial,sans-serif;color:#d6d6dc;font-size:17px;line-height:1.6">
<tr><td><img src="{B}email/rating-hero.jpg" width="600" alt="Cuey" style="display:block;width:100%;height:auto;border:0;color:#C8FF00;font-size:34px;font-weight:800;text-align:center"></td></tr>
<tr><td class="p" style="padding:32px 24px 0;color:#d6d6dc"><div style="font-size:34px;line-height:1.2;font-weight:800;color:#ffffff">How did it go<br>with <span style="color:#C8FF00">Cuey?</span></div><p style="margin:22px 0 0">Hi, it’s Avi from Cuey.</p><p style="margin:14px 0 0">Thank you for choosing Cuey. I hope everything worked just as it should.</p><p style="margin:14px 0 0">We want to keep getting better, and to make running the content at your event easy and professional.</p></td></tr>
<tr><td class="k" style="padding:28px 12px 0"><table {T} width="100%" bgcolor="#15161a" style="background:#15161a;border:1px solid #2a2b31;border-radius:18px"><tr><td align="center" style="padding:26px 4px 22px"><div style="font-size:20px;font-weight:700;color:#ffffff;padding-bottom:18px">How was it for you?</div><table {T}><tr>{st}</tr><tr><td align="center" style="padding-top:8px;font-size:13px;color:#a0a0aa">Poor</td><td colspan="3"></td><td align="center" style="padding-top:8px;font-size:13px;color:#a0a0aa">Excellent</td></tr></table></td></tr></table></td></tr>
<tr><td class="p" style="padding:26px 24px 0;color:#d6d6dc"><b style="color:#ffffff">Did something go wrong?</b><br>Just reply to this email. I read every answer.</td></tr>
<tr><td class="p" style="padding:26px 24px 32px"><table {T}><tr><td><img src="{B}email/avi.jpg" width="88" height="88" alt="Avi Berger" style="display:block;border-radius:50%;border:3px solid #C8FF00"></td><td style="padding-left:20px;font-size:17px;line-height:1.45;color:#d6d6dc">Thank you,<br><b style="color:#ffffff;font-size:20px">Avi Berger</b><br><span style="font-size:15px;color:#a0a0aa">Founder &amp; CEO, Cuey</span></td></tr></table></td></tr>
<tr><td class="p" style="padding:18px 24px 24px;border-top:1px solid #232329;font-size:12px;color:#8c8c96">You are getting this one-time email because you signed up for Cuey. <a href="{B}rate/#t={{{{T}}}}&amp;off=1" style="color:#a0a0aa;text-decoration:underline">Don’t send me emails like this</a><br><a href="{B}" style="color:#8c8c96;text-decoration:none">cuey.live</a></td></tr></table></td></tr></table></body></html>'''
X=f'''Hi, it's Avi from Cuey.

Thank you for choosing Cuey. I hope everything worked just as it should.

We want to keep getting better, and to make running the content at your event easy and professional. How was it for you?

Rate it here: {B}rate/#t={{{{T}}}}

Did something go wrong? Just reply to this email. I read every answer.

Thank you,
Avi Berger
Founder & CEO, Cuey

You are getting this one-time email because you signed up for Cuey. Don't send me emails like this: {B}rate/#t={{{{T}}}}&off=1'''
if __name__=='__main__':
    open('/tmp/g/rating.sql','w').write("insert into public.mail_templates(name,from_name,subject,html,body_text) values ('rating','Avi Berger, Cuey','How did it go with Cuey?',$h$"+H+"$h$,$x$"+X+"$x$) on conflict (name) do update set html=excluded.html,body_text=excluded.body_text,subject=excluded.subject,updated_at=now();")
