from django.shortcuts import render
from django.contrib.auth import authenticate, get_user_model
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken, TokenError
from rest_framework_simplejwt.views import TokenObtainPairView
from django.conf import settings
from django.db.models import Sum, F, FloatField, DecimalField, ExpressionWrapper
from django.db.models.functions import TruncMonth, TruncDate, TruncDay
from django.utils import timezone
from decimal import Decimal
import uuid
from .models import (
    Investments,
    Deposit,
    Withdrawal,
    Earning,
    Referral,
    DashboardStat,
    InvestmentPlan,
    TransactionLogs
)
from rest_framework import generics
from .serializers import (
    ActiveInvestmentSerializer,
    InvestmentPlanSerializer,
    InvestmentSerializer,
    TransactionLogSerializer,
)
from django.http import JsonResponse
from datetime import datetime
from .utils import log_transaction
User = get_user_model()


def home(request):
    data = {
        "Message": "server is runing successfully ",
        "Start time": datetime.now().strftime("%c"),
        "status": 200
    }
    return JsonResponse(data)


# ✅ PROTECTED VIEW
class ProtectedView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"message": f"Hello, {request.user.username}!"})


# ✅ REFRESH TOKEN FROM COOKIE
class RefreshFromCookieView(APIView):
    def post(self, request):
        refresh_token = request.COOKIES.get("refresh_token")

        if not refresh_token:
            return Response({"detail": "No refresh token found"}, status=401)

        try:
            token = RefreshToken(refresh_token)
            access_token = str(token.access_token)
            response = Response({"access": access_token}, status=200)

            # Optional: Rotate refresh tokens
            if settings.SIMPLE_JWT.get("ROTATE_REFRESH_TOKENS", False):
                new_refresh = token.rotate()
                response.set_cookie(
                    "refresh_token",
                    str(new_refresh),
                    httponly=True,
                    samesite="Lax",
                    secure=False,  # change to True in production
                    max_age=2 * 24 * 3600,
                )
            return response

        except TokenError:
            return Response({"detail": "Invalid refresh token"}, status=401)


# ✅ LOGIN VIEW — JWT + Cookie
class CookieTokenObtainView(APIView):
    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")

        if not email or not password:
            return Response({"detail": "Email and password required"}, status=400)

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({"detail": "Invalid email or password"}, status=400)

        user = authenticate(username=user.username, password=password)
        if user is None:
            return Response({"detail": "Invalid credentials"}, status=400)

        refresh = RefreshToken.for_user(user)
        access = str(refresh.access_token)

        response = Response({"access": access}, status=200)
        response.set_cookie(
            key="refresh_token",
            value=str(refresh),
            httponly=True,
            samesite="Lax",
            secure=False,  # change to True in production
            max_age=7 * 24 * 3600,
        )
        return response


# ✅ SIGNUP VIEW
@api_view(["POST"])
def signup_view(request):
    data = request.data
    firstname = data.get("firstname")
    lastname = data.get("lastname")
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")
    phone = data.get("phone")

    if not username or not email or not password:
        return Response(
            {"error": "Username, email, and password are required"},
            status=400,
        )

    if User.objects.filter(email=email).exists():
        return Response({"error": "Email already exists"}, status=400)

    user = User.objects.create_user(
        firstname=firstname,
        lastname=lastname,
        username=username,
        email=email,
        password=password,
        phone=phone,
    )

    return Response({"message": "User created successfully"}, status=201)


# ✅ PROFILE VIEW
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def profile_view(request):
    user = request.user
    data = {
        "firstname": user.first_name,
        "lastname": user.last_name,
        "username": user.username,
        "email": user.email,
        "phone": getattr(user, "phone", None),
    }
    return Response(data)


class InvestmentPlanListView(generics.ListAPIView):
    queryset = InvestmentPlan.objects.all()
    serializer_class = InvestmentPlanSerializer
    permission_classes = [IsAuthenticated]


class InvestmentCreateView(generics.CreateAPIView):
    queryset = Investments.objects.all()
    serializer_class = InvestmentSerializer
    permission_classes = [IsAuthenticated]
    
    def perform_create(self, serializer):
        user = self.request.user
        investment = serializer.save(user=user)
        ref_id = f"INV-{uuid.uuid4().hex[:8].upper()}"
        log_transaction(user, "INVESTMENT", investment.amount, ref_id, status="APPROVED")


class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        # ✅ Always recalculate stats for latest data
        DashboardStat.update_user_stats(user)

        stat = DashboardStat.objects.get(user=user)

        # 💼 Active investments
        active_investments = Investments.objects.filter(
            user=user, status="ACTIVE", end_date__gt=timezone.now()
        )
        active_investments_data = ActiveInvestmentSerializer(
            active_investments, many=True
        ).data

        # 📊 Chart Data (ROI over months)
        earnings_by_month, total_earnings = get_dashboard_data(user)

        chart_data = [
            {"month": e["month"].strftime("%c"), "earning": float(e["total"])}
            for e in earnings_by_month
        ]
        available_balance = (
            stat.total_deposits
            + total_earnings
            + stat.total_referral
            - stat.total_withdrawals
            - stat.total_investments
        )
        # 🧾 Final response
        data = {
            "balance": float(stat.balance),
            "available_balance": float(available_balance),
            "total_deposits": float(stat.total_deposits),
            "total_withdrawals": float(stat.total_withdrawals),
            "total_earnings": float(total_earnings),
            "total_referrals": float(stat.total_referral),
            "total_investments": float(stat.total_investments),
            "active_investments": active_investments_data,
            "chart_data": chart_data,
        }

        return Response(data)


def get_dashboard_data(user):
    """
    Returns monthly ROI earnings and total earnings.
    """
    active_investments = Investments.objects.filter(user=user, status="ACTIVE")

    # 🔹 Calculate ROI profit per month
    earnings_by_month = (
        active_investments
        .annotate(
            month=TruncMonth("start_date"),
            roi_amount=ExpressionWrapper(
                F("amount") * (F("roi") / Decimal("100")),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            ),
        )
        .values("month")
        .annotate(total=Sum("roi_amount"))
        .order_by("month")
    )

    total_earnings = sum(e["total"] for e in earnings_by_month) if earnings_by_month else Decimal("0")

    return earnings_by_month, total_earnings



class ReferralEarningsView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        ref_bonus = Decimal(request.data.get("bonus", "0"))
        stat = DashboardStat.objects.get(user=user)
        stat.total_referral += ref_bonus
        stat.save()

        ref_id = f"REF-{uuid.uuid4().hex[:8].upper()}"
        log_transaction(user, "REFERRAL", ref_bonus, ref_id, status="APPROVED")

        return Response({
            "message": "Referral bonus added!",
            "total_referrals": stat.total_referral
        })
    
@api_view(["POST", "GET"])
@permission_classes([IsAuthenticated])
def create_withdrawal(request):
    user = request.user
    amount = Decimal(request.data.get("amount", "0"))
    wallet_address = request.data.get("wallet_address", "")
    method = request.data.get("method", "Bitcoin")

    if amount <= 0:
        return Response({"message": "Invalid amount."}, status=400)

    if not wallet_address:
        return Response({"message": "Wallet address required."}, status=400)

    # 🔹 Get user's dashboard stats
    try:
        stat = DashboardStat.objects.get(user=user)
    except DashboardStat.DoesNotExist:
        return Response({"message": "Dashboard data not found."}, status=404)

    # 🔹 Compute available balance
    total_earnings = stat.total_earnings if hasattr(stat, "total_earnings") else 0
    available_balance = (
        stat.total_deposits
        + total_earnings
        + stat.total_referral
        - stat.total_withdrawals
        - stat.total_investments
    )

    # 🔹 Check balance
    if available_balance < amount:
        return Response({"message": "Insufficient balance."}, status=400)

    ref_id = f"WDL-{uuid.uuid4().hex[:8].upper()}"

    # 🔹 Create withdrawal record (don’t touch user.balance)
    withdrawal = Withdrawal.objects.create(
        user=user,
        amount=amount,
        wallet_address=wallet_address,
        method=method,
        reference_id=ref_id,
    )

    # 🔹 Log transaction
    log_transaction(user, "WITHDRAWAL", amount, ref_id, status=withdrawal.status)

    # 🔹 Optionally, update stat.total_withdrawals
    stat.total_withdrawals += amount
    stat.save()

    return Response({
        "message": "Withdrawal request submitted successfully.",
        "reference_id": ref_id,
        "available_balance": float(available_balance - amount),
        "status": "APPROVED"
    })



@api_view(["POST", "GET"])
@permission_classes([IsAuthenticated])
def create_deposit(request):
    user = request.user
    amount = Decimal(request.data.get("amount", "0"))
    ref_id = f"DEP-{uuid.uuid4().hex[:8].upper()}"

    deposit = Deposit.objects.create(user=user, amount=amount, reference=ref_id)



    # Log the deposit
    log_transaction(user, "DEPOSIT", amount, ref_id, status=deposit.status)

    return Response({"message": "Deposit successful", "reference_id": ref_id})




@api_view(["GET"])
@permission_classes([IsAuthenticated])
def user_transactions(request):
    user = request.user
    transactions = TransactionLogs.objects.filter(user=user).order_by("-created_at")
    serializer = TransactionLogSerializer(transactions, many=True)
    return Response(serializer.data)

