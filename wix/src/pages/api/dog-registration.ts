import type { APIRoute } from 'astro';
import { httpClient } from '@wix/essentials';
import { FORM_ID, FORM_API, parseRegistration, isImage, FormError } from '../../lib/registration';
export const prerender = false;
const MAX_BODY=10*1024*1024+64*1024;
const json=(data:object,status=200)=>new Response(JSON.stringify(data),{status,headers:{'Content-Type':'application/json','Cache-Control':'no-store'}});
const requestWix=(url:string,body:object)=>httpClient.fetchWithAuth(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
export const POST:APIRoute=async({request,url})=>{
  const origin = request.headers.get('origin');
  const validOrigin = origin === url.origin || origin === 'https://www.woofland.co.nz' || origin === 'https://woofland.co.nz';
  if (!validOrigin || request.headers.get('X-Woofland-Registration') !== '1') {
    return json({ ok: false, message: 'Please open the registration form on the Woofland website.' }, 403);
  }
  if(!request.headers.get('content-type')?.startsWith('multipart/form-data;'))return json({ok:false,message:'Invalid form submission.'},415);
  const length = Number(request.headers.get('content-length') ?? 0);
  if (length > MAX_BODY || !request.body) return json({ ok: false, message: 'Please choose an image up to 10 MB.' }, 413);
  try {
    // Some hosting proxies send streamed requests without a Content-Length header.
    const reader = request.body.getReader();
    const chunks: ArrayBuffer[] = [];
    let size = 0;
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > MAX_BODY) {
        await reader.cancel();
        return json({ ok: false, message: 'Please choose an image up to 10 MB.' }, 413);
      }
      chunks.push(new Uint8Array(value).buffer);
    }
    const body = new Response(new Blob(chunks), { headers: { 'Content-Type': request.headers.get('content-type')! } });
    const { values, file } = parseRegistration(await body.formData());
    const submissionValues: Record<string, unknown> = { ...values };
    if(file){
      const bytes=new Uint8Array(await file.arrayBuffer());
      if(!isImage(bytes,file.type))throw new FormError('Please upload a valid image.');
      // Official Wix Forms media upload method. Targets existing registration attachment field.
      const filename=(file.name||'vaccination-image').replace(/[^a-zA-Z0-9._-]/g,'_').slice(-200);
      const response=await requestWix(FORM_API+'/media-upload-url',{formId:FORM_ID,filename,mimeType:file.type,uploadTarget:'fileUpload_1'});
      if(!response.ok)return json({ok:false,message:'We couldn’t prepare the vaccination upload. Please try again.'},502);
      const {uploadUrl}=await response.json();
      const target=new URL(uploadUrl);
      if(target.protocol!=='https:'||!(target.hostname==='upload.wixmp.com'||target.hostname.endsWith('.wixmp.com')))return json({ok:false,message:'We couldn’t prepare the vaccination upload. Please contact us.'},502);
      const uploaded=await fetch(target,{method:'PUT',headers:{'Content-Type':file.type},body:bytes,redirect:'error'});
      if(!uploaded.ok)return json({ok:false,message:'The vaccination image did not upload. Please try again.'},502);
      const { file: savedFile } = await uploaded.json();
      if (!savedFile?.id || savedFile.mediaType !== 'IMAGE') {
        return json({ ok: false, message: 'Wix could not verify the uploaded image. Please choose another image.' }, 502);
      }
      submissionValues.fileUpload_1 = [{
        fileId: savedFile.id,
        displayName: savedFile.displayName || filename,
        // The staff email and Jungle Chief only get a link to the file when its address is sent too.
        url: `https://static.wixstatic.com/media/${savedFile.id}`,
        fileType: file.type
      }];
    }
    // No admin elevation or API key; keep the visitor context & original form spam policy.
    const response=await requestWix(FORM_API,{submission:{formId:FORM_ID,submissions:submissionValues}});
    if(!response.ok){
      // No customer PII or file URLs in logs or error response.
      if(response.status===428)return json({ok:false,message:'Wix could not verify this registration. Please use the existing registration form or contact us.'},428);
      return json({ok:false,message:'We couldn’t confirm your registration. Please contact Woofland.'},502);
    }
    const {submission}=await response.json();
    if (submission?.formId === FORM_ID && submission.id) {
      if (submission.status === 'PENDING') return json({ ok: true, processing: true, reference: submission.id }, 202);
      if (submission.status === 'CONFIRMED') return json({ ok: true, reference: submission.id });
    }
    return json({ ok: false, message: 'Please contact Woofland to check whether your registration arrived before submitting again.' }, 502);
  }catch(err){
    if(err instanceof FormError)return json({ok:false,message:err.message},400);
    return json({ok:false,message:'We could not confirm your registration. Please contact Woofland.'},502);
  }
};
