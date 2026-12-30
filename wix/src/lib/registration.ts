// Existing Wix Forms schema. Do not create another collection or form.
export const FORM_ID = '784d9d8e-873f-4433-b706-89d313925717';
export const FORM_API = 'https://www.wixapis.com/form-submission-service/v4/submissions';
const required = ['dropdown_1','firstName_1','lastName_1','phone_1','address_1','email_2','text_6','text_7','text_1','text_4','text_2','date_2','radio_3','radio_2'] as const;
const optional = ['text_5','text_9','text_10','text_8'] as const;
const choices: Record<string,readonly string[]> = {
  dropdown_1:['Dog daycare ','Dog boarding','Both dogdaycare and boarding','Other services'],
  radio_3:['Male','Male (Neutered)','Female','Female (Spayed)'],
  radio_2:['Yes','No'],
};
const max: Record<string,number> = {firstName_1:100,lastName_1:100,phone_1:50,email_2:250};
const imageTypes = ['image/jpeg','image/png','image/webp'];
export class FormError extends Error {}
type Values = Record<string,string|boolean>;
export function parseRegistration(data:FormData) {
  if(data.get('company_website')) throw new FormError('Please reload the form and try again.');
  const values:Values = {};
  for(const name of [...required,...optional]){
    const raw=data.get(name);
    if(raw!==null && typeof raw!=='string') throw new FormError('Invalid form details.');
    const value=typeof raw==='string'?(name in choices?raw:raw.trim()):'';
    if(required.includes(name as typeof required[number])&&!value.trim()) throw new FormError('Please complete all required fields.');
    if(value.length>(max[name]??1000)) throw new FormError('One of the values is too long.');
    if(name in choices&&!choices[name].includes(value)) throw new FormError('Please select an available option.');
    if(value)values[name]=value;
  }
  const rawPhone=String(values.phone_1);
  if(!/^\+?[\d\s().-]{6,50}$/.test(rawPhone))throw new FormError('Please check your phone number.');
  let phone=rawPhone.replace(/[\s().-]/g,'');
  if(phone.startsWith('00'))phone='+'+phone.slice(2);
  else if(phone.startsWith('0'))phone='+64'+phone.slice(1);
  else if(!phone.startsWith('+'))phone='+'+phone;
  if(!/^\+[1-9]\d{6,14}$/.test(phone))throw new FormError('Please enter a valid phone number, including country code if outside New Zealand.');
  values.phone_1=phone;
  if(!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(values.email_2)))throw new FormError('Please check your email address.');
  const dob=String(values.date_2);
  const today=new Date();
  const nz=new Intl.DateTimeFormat('en-CA',{timeZone:'Pacific/Auckland',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(today);
  const ymd=['year','month','day'].map(t=>nz.find(p=>p.type===t)?.value).join('-');
  if(!/^\d{4}-\d{2}-\d{2}$/.test(dob)||!Number.isFinite(Date.parse(dob))||new Date(dob).toISOString().slice(0,10)!==dob||dob>ymd)throw new FormError('Please check your dog’s date of birth.');
  values.checkbox_1=data.get('checkbox_1')==='true';
  const upload=data.get('fileUpload_1');
  const file=upload instanceof File && upload.size>0 ? upload : null;
  if(file && (!imageTypes.includes(file.type)||file.size>10*1024*1024))throw new FormError('Please choose a JPEG, PNG or WebP image up to 10 MB.');
  return {values,file};
}
export function isImage(bytes:Uint8Array,type:string){
  if(type==='image/jpeg')return bytes.length>=3&&bytes[0]===255&&bytes[1]===216&&bytes[2]===255;
  if(type==='image/png')return bytes.length>=8&&[137,80,78,71,13,10,26,10].every((b,i)=>bytes[i]===b);
  if(type==='image/webp')return bytes.length>=12&&String.fromCharCode(...bytes.slice(0,4))==='RIFF'&&String.fromCharCode(...bytes.slice(8,12))==='WEBP';
  return false;
}
