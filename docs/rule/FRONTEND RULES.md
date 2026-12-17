# FRONTEND CODING RULES

## 2.1. Technology

- Angular
- TypeScript
- RxJS
- Angular Signals khi phù hợp
- Angular Reactive Forms
- HTTP Client

## 2.2. Folder structure

```text
src/
├── app/
│   ├── core/
│   │   ├── auth/
│   │   ├── guards/
│   │   ├── interceptors/
│   │   ├── services/
│   │   └── core.config.ts
│   │
│   ├── shared/
│   │   ├── components/
│   │   ├── directives/
│   │   ├── pipes/
│   │   └── models/
│   │
│   ├── features/
│   │   ├── transactions/
│   │   │   ├── components/
│   │   │   ├── pages/
│   │   │   ├── services/
│   │   │   ├── models/
│   │   │   └── transactions.routes.ts
│   │   │
│   │   ├── reconciliation/
│   │   ├── exceptions/
│   │   └── dashboard/
│   │
│   ├── layouts/
│   └── app.config.ts
│
└── assets/
```

## 2.3. Component rules

- Component chỉ phụ trách giao diện và tương tác người dùng.
- Không gọi API trực tiếp trong component.
- Không chứa business logic phức tạp trong component.
- Không viết SQL hoặc xử lý dữ liệu nghiệp vụ trong component.
- Component có thể sử dụng Facade/Service để lấy dữ liệu

Ví dụ:

```typescript
@Component({
  selector: 'app-transaction-list',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './transaction-list.component.html'
})
export class TransactionListComponent {
  private readonly transactionFacade =
    inject(TransactionFacade);

  transactions = this.transactionFacade.transactions;
}
```

## 2.4. Service rules

Service chịu trách nhiệm giao tiếp API hoặc xử lý nghiệp vụ phù hợp với phạm vi của nó.

Phân biệt:

- API Service: Chỉ chịu trách nhiệm HTTP request.
- Facade Service: Điều phối dữ liệu và state cho UI.
- Utility Service: Xử lý chức năng dùng chung.

Ví dụ:

```typescript
@Injectable({
  providedIn: 'root'
})
export class TransactionApiService {
  private readonly http = inject(HttpClient);

  getTransactions() {
    return this.http.get<Transaction[]>(
      '/api/v1/transactions'
    );
  }
}
```

Không được:

- Gọi HttpClient trực tiếp trong component.
- Tạo nhiều API service cho cùng một endpoint.
- Để component tự xây dựng URL API.
- Để service chứa quá nhiều nghiệp vụ không liên quan.

## 2.5. Memory management – Angular

Bắt buộc chú ý:

- Sử dụng async pipe khi phù hợp.
- Sử dụng takeUntilDestroyed() cho subscription cần quản lý vòng đời.
- Không subscribe lồng nhau nếu có thể sử dụng switchMap, mergeMap hoặc concatMap.
- Không giữ subscription không cần thiết.
- Không tạo event listener mà không cleanup.
- Không giữ reference tới component đã destroy.
- Sử dụng trackBy hoặc track trong @for.
- Lazy loading các feature lớn.
- Không lưu danh sách hàng chục nghìn giao dịch trong component state nếu chưa cần thiết.
- Sử dụng server-side pagination cho dữ liệu lớn.

## 2.6. API rules

- Tất cả API phải đi qua API Service.
- Base URL phải được quản lý tập trung.
- Không hardcode token.
- Không hardcode environment URL trong component.
- Có interceptor xử lý authentication và lỗi chung.
- Có loading, empty state và error state.
- Không hiển thị stack trace hoặc lỗi backend trực tiếp cho người dùng.

## 2.7. Frontend quality

- Không bỏ qua TypeScript type checking.
- Hạn chế any.
- Không để console.log trong production.
- Không để code commented-out không có lý do.
- Có unit test cho logic quan trọng.
- Có lint và format trước khi merge.

---