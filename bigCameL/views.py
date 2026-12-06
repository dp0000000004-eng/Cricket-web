import os
import requests
import random
import secrets
import requests
import logging
from django.views import View
from django.shortcuts import render, redirect, resolve_url
from .models import Teams, Players, Matches, Venues, About_venue, TotalSit, Video
from .models import Champs, Blog, SitPrice, FanOfIPL, IPLMeta
from django.contrib.auth import authenticate, login, logout
from django.utils.http import url_has_allowed_host_and_scheme
from django.contrib import messages
from .forms import BookingForm, UserForm, FamForm
# from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from rest_framework.renderers import TemplateHTMLRenderer, JSONRenderer
from rest_framework.decorators import api_view, renderer_classes
from dotenv import load_dotenv
from .serializers import TeamsSerializer, VideoSerializers, MetaSerializer
from rest_framework_xml.renderers import XMLRenderer
from rest_framework.response import Response
from .serializers import VenuesSerializer, PlayerSerializer, AboutVenueSerializer
from rest_framework_yaml.renderers import YAMLRenderer
from rest_framework_csv.renderers import CSVRenderer
from .serializers import ChampsSerializer, BlogSerializer, MatchesSerializer
from .serializers import FamSerializer
from django.http import HttpResponse
from requests import RequestException
from django.http import JsonResponse
from rest_framework.views import APIView
from rest_framework.renderers import BrowsableAPIRenderer
from rest_framework.decorators import throttle_classes, permission_classes
from rest_framework.throttling import UserRateThrottle, AnonRateThrottle
from rest_framework.permissions import IsAuthenticated
from django.core.paginator import Paginator, EmptyPage
from .throttles import MatchesThrottle
from rest_framework_api_key.models import APIKey
from rest_framework_api_key.permissions import HasAPIKey
from django.template.loader import render_to_string
from .models import TotalBooked
from django.utils import timezone




@api_view(['GET', 'POST'])
@renderer_classes([TemplateHTMLRenderer, JSONRenderer, XMLRenderer, CSVRenderer, YAMLRenderer])
def team_view(request):
    teams = Teams.objects.all()
    teams_serializer = TeamsSerializer(teams, many=True)
    return Response(
        {
            'teams':teams_serializer.data
        },
        template_name='pl/teams.html'
    )


@api_view(['POST', 'GET'])
@renderer_classes([TemplateHTMLRenderer, JSONRenderer, XMLRenderer, YAMLRenderer, CSVRenderer])
def player_view(request, team_id):
    players = Players.objects.filter(team=team_id).select_related('team', 'code').all()
    playersSerializer = PlayerSerializer(players, many=True)
    return Response({'players':playersSerializer.data} ,template_name="pl/players.html")

@api_view(['GET', 'POST'])
@renderer_classes([TemplateHTMLRenderer, JSONRenderer])
def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == "POST":
        user = authenticate(
            request._request,
            username=request.POST.get('username'),
            password=request.POST.get('password'),
        )

        if user is None:
            return Response(
                {"success": False, "error": "Invalid Username or password!"},
                status=401,
            )

        login(request._request, user)

        next_url = request.POST.get('next') or request.GET.get('next')
        if not next_url or not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
            next_url = resolve_url('home')   # role-based logic can go here

        return Response({"success": True, "redirect_url": next_url})

    return Response({"msg": "hello"}, template_name="pl/login.html")

logger = logging.getLogger(__name__)

@api_view(['GET'])
@renderer_classes([TemplateHTMLRenderer, JSONRenderer, XMLRenderer, YAMLRenderer])
@throttle_classes([AnonRateThrottle])
def home(request):

    

    load_dotenv()

    try:

        api_key = os.getenv('openwether_api_key')

        lat = float(os.getenv('lat'))
        lon = float(os.getenv('lon'))
        Temp = None
        Weather = None
        Wind_speed = None

    
        url = f"https://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&units=metric&appid={api_key}"
        response = requests.get(url)
        data = response.json()


        Temp = data['list'][0]['main']['temp']
        Weather = data['list'][0]['weather'][0]['description']
        Wind_speed = data['list'][0]['wind']['speed']

        

        ipl = IPLMeta.objects.all()
        videos = Video.objects.all()
        metaSerializer = MetaSerializer(ipl, many=False)
        videosSerializer = VideoSerializers(videos, many=True)


        return Response(

            {
                # 'data':data,
                "videos":videosSerializer.data, 
                "ipl":metaSerializer.data,
                "temp":Temp,
                "wethr_desc":Weather,
                "wind":Wind_speed
            },

            template_name='pl/home.html'
        )

    except Exception as e:
        logger.error(f"The Error is: {type(e).__name__} : {e}")


        ipl = IPLMeta.objects.all()
        videos = Video.objects.all()
        metaSerializer = MetaSerializer(ipl, many=True)
        videosSerializer = VideoSerializers(videos, many=True)

    


        return Response(

            {
                # 'data':data,
                "videos":videosSerializer.data, 
                "ipl":metaSerializer.data,
                "temp":None,
                "wethr_desc": None,
                "wind":None,
                "error":str(type(e).__name__)
            },

            template_name='pl/home.html'
        )


"""
This class Based view is for experiment purpose 
For production server Use function baserd view insted
"""
class Home(APIView):

    renderer_classes = [TemplateHTMLRenderer]

    

    template_name = "pl/home.html"


    def get(self, request):
        return Response(template_name=self.template_name)




@api_view(['POST', 'GET'])
@renderer_classes([TemplateHTMLRenderer, JSONRenderer, XMLRenderer, CSVRenderer])
@permission_classes([IsAuthenticated])
def about_venue(request, venue_id):
    about_venues = About_venue.objects.filter(id=venue_id).select_related('stadium_name')
    about_venueSerializer = AboutVenueSerializer(about_venues, many=True)
    
    return Response(
        {
            'about_venues':about_venueSerializer.data,
        }
        ,
        template_name='pl/about_venue.html'
    )




@api_view(['GET'])
@renderer_classes([TemplateHTMLRenderer, JSONRenderer, XMLRenderer, CSVRenderer])
@throttle_classes([MatchesThrottle])
def matches_view(request):
    matches = Matches.objects.all().select_related('team1', 'team2' , 'venue', 'home_of', 'city')
    matchesSerializer = MatchesSerializer(matches, many=True)
    return Response({"matches":matchesSerializer.data}, template_name="pl/matches.html")






@api_view([ 'GET'])
@renderer_classes([TemplateHTMLRenderer, JSONRenderer, XMLRenderer])
def venue_view(request):
    venues = Venues.objects.all()
    venuesSerializer = VenuesSerializer(venues, many=True)
    return Response(
        
        {
            "venues":venuesSerializer.data
        },

        template_name="pl/venues.html"
    )

@api_view(['GET', 'POST'])
@renderer_classes([TemplateHTMLRenderer, JSONRenderer, XMLRenderer])
def booking(request):
    if request.user.is_authenticated:

        c_username = request.user.username
        email = request.user.email

        user_data = {
            "username":c_username,
            "email":email
        }

        greetMsg = [
            "welcome ",
            "Have a Good day ",
            "Hello, ",
            "nice coffee, "
        ]
        

        sit_left = TotalSit.objects.first().sit_available
        vip_sit_price = SitPrice.objects.all()[0].price
        normal_sit_price = SitPrice.objects.all()[1].price
        nothing_left = 0

        if sit_left == nothing_left:
            info_msg = messages.info(request, message="No sit available")
            return Response({"info_msg":info_msg, "greet":random.choice(greetMsg)}, template_name= "pl/book.html" )
        

        sit_available = TotalSit.objects.all()

        if sit_left != nothing_left:
            if request.method == "POST":

                # DRF exposes JSON/form payloads through request.data; Django
                # requests expose form submissions through request.POST.

                payload = getattr(request, "data", request.POST)
                if  int(payload.get('vip')) or 0  == 0 and int(payload.get('normal')) or 0 == 0:
                    return Response({"message":messages.error(request, message="not a valid number")})

                new_book = TotalBooked()
                new_book.vip = int(payload.get('vip') or 0)
                new_book.normal = int(payload.get('normal') or 0)
                new_book.user_data = {"email":request.user.email, "username":request.user.username}
                new_book.save()

            if request.accepted_renderer.format == "html":

                return Response({
                    "form":BookingForm(request.POST), 
                    "total_available":sit_available,
                    "vip_price":vip_sit_price, 
                    "normal_price":normal_sit_price, 
                    "greet":random.choice(greetMsg), 
                    "user_data":request.user.username,
                }
                ,
                template_name="pl/book.html" )
            else:
                return Response(
                    
                    {
                    "total_available":list(sit_available.values()),
                    "vip_price":vip_sit_price, 
                    "normal_price":normal_sit_price, 
                    "greet":random.choice(greetMsg), 
                    "user_data":request.user.username,
                    },template_name="pl/book.html"
                )
    else:
        return redirect("login")


def createAccount(request):

    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        raw_password = request.POST.get("password")

        request.session['user_data'] = {
            'username':username,
            'password':raw_password,
            'email':email
        }
        otp_sender(request)


        return redirect('otp')


    return render(request, "pl/create_a_c.html")

logger = logging.getLogger(__name__)


def otp_sender(request):
    load_dotenv()
    otp_min = int(os.getenv('otp_min_range', '100000'))
    otp_max = int(os.getenv('otp_max_range', '999999'))
    if otp_min > otp_max:
        raise ValueError("otp_min_range must not be greater than otp_max_range")

    otp = str(otp_min + secrets.randbelow(otp_max - otp_min + 1))
    now = int(timezone.now().timestamp())
    request.session['saved_otp'] = {
        'otp': otp,
        'created_at': now,
        'expires_at': now + 600,
        'resend_at': now + 60,
    }
    email_sender(request, otp)

    return otp


def email_sender(request, otp):

    data = request.session.get('user_data')
    

    username = data['username']
    email = data['email']

    expiry_minutes = 10
    
    app_name = "CrickWat"

    html = render_to_string("email.html", {
        "otp": otp,
        "user_name": username,
        "app_name": app_name,
        "expiry_minutes": expiry_minutes,
    })
    text = f"Hi {username}, your {app_name} verification code is {otp}. It expires in {expiry_minutes} minutes."

    try:
        response = requests.post(
            "https://api.brevo.com/v3/smtp/email",
            headers={
                "api-key": os.getenv('brevo_api_key'),
                "Content-Type": "application/json",
            },
            json={
                "sender": {"name": "PawBytes Team", "email": os.getenv('brevo_user')},
                "to": [{"email": email, "name": username}],
                "subject": f"{otp} is your {app_name} verification code",
                "htmlContent": html,
                "textContent": text,
            },
            timeout=10,
        )


        response.raise_for_status()
        return True
    except Exception as e:
        logger.error(f"The error is: {type(e).__name__}: {e}")
        return False



def email_validator(request):

    load_dotenv()
    saved_otp = request.session.get('saved_otp')
    otp = saved_otp.get('otp')


    data = request.session.get('user_data')

    if not data:
        return redirect('createAccount')

    username = data['username']
    password = data['password']
    email = data['email']

    if request.method == "POST":
        print("POST done")
        print(saved_otp.get('otp'))

        submitted_otp = request.POST.get('otp', '').strip()
        print(submitted_otp)
        now = int(timezone.now().timestamp())


        if (
            saved_otp
            and submitted_otp == saved_otp.get('otp')
        ):
            user = User(username=username, email=email)
            user.set_password(password)
            user.save()
            request.session.pop('user_data', None)
            messages.success(request, message="OTP verified successfully")
            return redirect('home')

        
        request.session.pop('saved_otp', None)
        

        messages.error(request, message="Invalid or expired OTP")
        return render(request, "pl/email_otp.html", {"email_sent": False})

    return render(request, "pl/email_otp.html")
    

    



def logout_view(request):
    logout(request)
    return redirect("home")



@api_view(['GET'])
@renderer_classes([TemplateHTMLRenderer, JSONRenderer, XMLRenderer, YAMLRenderer, CSVRenderer])
def champs(request):
    champs = Champs.objects.all()
    champsSerializer = ChampsSerializer(champs, many=True)
    return Response({"champs":champsSerializer.data}, template_name="pl/champs.html")


@api_view([ 'GET'])
@renderer_classes([TemplateHTMLRenderer, JSONRenderer, XMLRenderer, YAMLRenderer, CSVRenderer])
def blog_view(request, team_id):
    champs_ = Champs.objects.all().count()
    champs_count = []

    for c in range(champs_):
        champs_count.append(c+1)

    
    last_count = Champs.objects.count()

    if team_id > last_count:
        return redirect('blog')
    if team_id <= last_count:
        blog = Blog.objects.get(pk=team_id)
        blogSerializer = BlogSerializer(blog, many=False)
        if team_id == 0:
            return redirect('blog')
        
        return Response(
            {
            "blog":blogSerializer.data, 
            "team_id":team_id, 
            "last_count":last_count, 
            "champs_count":champs_count
            },
            template_name='pl/blog.html'
        )



@api_view(['GET','POST'])
@renderer_classes([TemplateHTMLRenderer, JSONRenderer, XMLRenderer, YAMLRenderer, CSVRenderer])
def fam_view(request):
    is_ajax = request.headers.get("x-requested-with") == "XMLHttpRequest"

    if request.user.is_authenticated:

        fams = FanOfIPL.objects.all()

        greetings = [
            "Thanks for the love, have a nice day!",
            "Wishing you joy and sunshine all day long!",
            "Stay positive, stay happy, stay blessed!",
            "Good vibes only — keep smiling!",
            "May your day be filled with peace and laughter!",
            "Sending warm wishes your way!",
            "Happiness looks good on you — enjoy your day!",
            "Gratitude makes the day brighter!",
            "Cheers to a wonderful day ahead!",
            "Keep shining, the world needs your light!"
        ]


        if request.method == 'POST':
            form = FamForm(request.POST, request.FILES)
            if form.is_valid():
                fam = form.save(commit=False)
                fam.username = request.user
                fam.save()
                if is_ajax:
                    return JsonResponse({"message": "Upload successful."})
                messages.success(request, "Done  ")
                return redirect("fam")
            if is_ajax:
                return JsonResponse({"errors": form.errors.get_json_data()}, status=400)
        else:
            form = FamForm()


        perpage = request.query_params.get('perpage', default=3)
        page = request.query_params.get('page', default=1)


        fams = FanOfIPL.objects.all()
        paginator = Paginator( fams, per_page=perpage)

        try:
            fams = paginator.page(number=page)
        except EmptyPage:
            fams = []
        
        famSerializer = FamSerializer(fams, many=True)
        if request.accepted_renderer.format == "html":
            
            return Response(
                    {
                        "form":form, 
                        "greetings":random.choice(greetings), 
                        "fams":famSerializer.data
                    }, 
                    template_name="pl/fam.html")
        
        else:
            return Response({
                
                    "greetings":random.choice(greetings), 
                    "fams":famSerializer.data
                },

                template_name="pl/fam.html"
            )
    else:
        if request.method == 'GET' and is_ajax:
            # return JsonResponse({"error": "You must be logged in to upload."}, status=403)

            perpage = request.query_params.get('perpage', default=3)
            page = request.query_params.get('page', default=1)


            fams = FanOfIPL.objects.all()
            paginator = Paginator( fams, per_page=perpage)

            try:
                fams = paginator.page(number=page)
            except EmptyPage:
                fams = []
            
            famSerializer = FamSerializer(fams, many=True)
            return Response(
                {
                    'fams':famSerializer.data
                },
                template_name="pl/fam.html"
            )
    data = {"greetings": random.choice(greetings), "fams": famSerializer.data}

    

def delete_fan_data(request, fan_id):
    fan = FanOfIPL.objects.get(id=fan_id)

    fan.delete()
    fan.fan_image.delete(save=False)
    return redirect("fam")



# @api_view(['GET', 'POST'])
# @renderer_classes([JSONRenderer, BrowsableAPIRenderer])
# def totalSitAPIView(request):
#     items = TotalSit.objects.all()[0]

#     sitSerializer = TotalSitSerializer(items)

#     store_data = TotalSitSerializer(data=request.data)
#     store_data.is_valid(raise_exception=True)
#     store_data.save()

#     return Response(
#         {"items":sitSerializer.data}
#     )


def getJWTToken(request):
    return render(request, 'pl/jwtToken.html')


def refreshJWTToken(request):
    return render(request, 'pl/jwtRefresh.html')
    


@permission_classes([HasAPIKey])

def generateAPIkey(request):

    if request.method == "POST":

        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            api_key, key = APIKey.objects.create_key(name="my-remote-service")


            return render(request, 'pl/APIKey.html', {"key":key, "prefix":api_key.prefix})

        else:
            return render(request, 'pl/APIKey.html', {"error":"Invalid Credentials !"})


    return render(request, 'pl/APIKey.html')


def check(request):
    return HttpResponse({("Hello, World")})



def service_page_view(request):
    return render(
        request, "pl/"
    )